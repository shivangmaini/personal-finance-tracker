"""
routes/upload.py — Financial Document Upload (Phase 7: identity matching + reset)
----------------------------------------------------------------------------------
Pipeline for each uploaded PDF:

    1. pdfplumber extracts text layer (no OCR — Path B scope).
    2. financial_parser.parse_document_text() →
         { account_holder, bank_name, transactions: [...] }
    3. identity_matcher decides:
         • Does account_holder match any existing Individual?
         • If yes  → reuse that individual_id.
         • If no   → create a new Individual row.
    4. Document.individual_id  is set.
    5. Every parsed Transaction gets that same individual_id.

Two dedup mechanisms:

  • Per-filename dedup (_remove_duplicate_document):
        Re-uploading a file with the same `original_name` replaces the
        prior instance — DB rows AND file on disk. Different filenames
        still accumulate normally.

  • Full reset (NEW: triggered by "Clear previous uploads first" checkbox):
        When the user ticks the box on the upload form, EVERY document,
        transaction, individual, and on-disk PDF for this user is wiped
        BEFORE the new batch is processed. Addresses the "history not
        refreshing" issue.
"""
import os
import uuid
import logging
from datetime import date
from pathlib import Path

from flask import Blueprint, redirect, url_for, flash, request, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import Transaction, Category, Document, Individual
from renderer import page_upload, page_document_detail

logger = logging.getLogger(__name__)

upload = Blueprint('upload', __name__, url_prefix='/upload')

ALLOWED_EXTENSIONS = {'pdf'}


def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_upload_dir() -> Path:
    base = Path(current_app.root_path) / 'uploads'
    base.mkdir(parents=True, exist_ok=True)
    return base


def get_user_upload_dir(user_id: int) -> Path:
    user_dir = get_upload_dir() / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


# ── PDF → structured data ─────────────────────────────────────────────────
def process_document_file(filepath: str, original_name: str) -> dict:
    """Pure extraction step. No DB writes happen here."""
    result = {
        'transactions': [], 'document_type': 'other',
        'account_holder': None, 'bank_name': None,
        'summary': {'total_income': 0.0, 'total_expense': 0.0, 'total_transactions': 0},
        'error': None,
    }

    raw_text = ''
    try:
        import pdfplumber
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text(x_tolerance=3, y_tolerance=3)
                if page_text:
                    raw_text += page_text + '\n'
    except Exception as e:
        logger.warning(f"pdfplumber failed for {filepath}: {e}")
        result['error'] = f"Could not read this PDF: {e}"
        return result

    if not raw_text.strip():
        result['error'] = (
            'This PDF has no extractable text layer (it looks scanned). '
            'Image OCR is not supported in this build — please upload a '
            'text-based PDF export from your bank instead.'
        )
        return result

    try:
        from services.financial_parser import parse_document_text
        parsed = parse_document_text(raw_text, original_name)
        result.update(parsed)
    except Exception as e:
        result['error'] = f"Financial parsing failed: {e}"
        return result

    return result


# ── Identity resolution ───────────────────────────────────────────────────
def _resolve_individual(detected_name: str | None, user_id: int) -> Individual:
    """
    Return the Individual that owns this PDF — either an existing
    fuzzy-matched one, or a freshly-created one. Never None.
    """
    from services.identity_matcher import find_match, canonical_name

    existing = [
        (i.id, i.name)
        for i in Individual.query.filter_by(user_id=user_id).all()
    ]

    matched_id = find_match(detected_name or '', existing)
    if matched_id is not None:
        return db.session.get(Individual, matched_id)

    display = canonical_name(detected_name) if detected_name else 'Unknown'
    new_ind = Individual(name=display, user_id=user_id)
    db.session.add(new_ind)
    db.session.flush()
    logger.info(f"Created new Individual: {display} (#{new_ind.id})")
    return new_ind


# ── Per-filename dedup helper ────────────────────────────────────────────
def _remove_duplicate_document(original_name: str, user_id: int) -> None:
    """
    If the user re-uploads a file with the same original name, delete
    the previous instance (DB rows + file on disk) so the new upload
    doesn't double-count.
    """
    duplicates = (
        Document.query
        .filter_by(user_id=user_id, original_name=original_name)
        .all()
    )
    for old_doc in duplicates:
        Transaction.query.filter_by(
            user_id=user_id, document_id=old_doc.id
        ).delete()

        try:
            if old_doc.file_path and os.path.exists(old_doc.file_path):
                os.remove(old_doc.file_path)
        except Exception as e:
            logger.warning(f"Could not delete old file {old_doc.file_path}: {e}")

        old_individual_id = old_doc.individual_id
        db.session.delete(old_doc)
        db.session.flush()

        if old_individual_id:
            remaining = Document.query.filter_by(
                user_id=user_id, individual_id=old_individual_id
            ).count()
            if remaining == 0:
                ind = db.session.get(Individual, old_individual_id)
                if ind and ind.user_id == user_id:
                    db.session.delete(ind)
                    db.session.flush()
                    logger.info(f"Removed orphan Individual #{old_individual_id}")

    if duplicates:
        db.session.commit()
        logger.info(
            f"Replaced {len(duplicates)} previous upload(s) of '{original_name}'"
        )


# ── Full-reset helper (NEW for the "Clear previous uploads first" checkbox) ─
def _wipe_all_user_data(user_id: int) -> int:
    """
    Delete EVERY Document, Transaction, Individual, and on-disk PDF
    belonging to this user.

    Returns the number of documents removed (for logging / flash message).

    Order matters:
      1. Delete transactions (FK to Document and Individual).
      2. Delete documents + their files on disk.
      3. Delete individuals (now orphan-safe because step 1 cleared FKs).
    """
    # ── 1. Transactions ─────────────────────────────────────────────────
    txn_count = Transaction.query.filter_by(user_id=user_id).delete()

    # ── 2. Documents (with file cleanup) ────────────────────────────────
    docs = Document.query.filter_by(user_id=user_id).all()
    doc_count = len(docs)
    for doc in docs:
        try:
            if doc.file_path and os.path.exists(doc.file_path):
                os.remove(doc.file_path)
        except Exception as e:
            logger.warning(f"Could not delete file {doc.file_path}: {e}")
        db.session.delete(doc)

    # ── 3. Individuals (all of them — they're all orphans now) ──────────
    ind_count = Individual.query.filter_by(user_id=user_id).delete()

    db.session.commit()
    logger.info(
        f"Wiped user {user_id}'s data: "
        f"{doc_count} docs, {txn_count} txns, {ind_count} individuals"
    )
    return doc_count


# ══════════════════════════════════════════════════════════
# UPLOAD  —  GET shows the page, POST processes files
# ══════════════════════════════════════════════════════════
@upload.route('/', methods=['GET', 'POST'])
@login_required
def upload_documents():
    from forms import UploadForm
    form = UploadForm()

    if request.method == 'POST':
        files = request.files.getlist('statements')

        if not files or all(f.filename == '' for f in files):
            flash('Please select at least one PDF file to upload.', 'warning')
            return redirect(url_for('upload.upload_documents'))

        # ── NEW: honor the "Clear previous uploads first" checkbox ──────
        # The renderer's upload form has a checkbox named `reset_first`
        # with value="1". When ticked, wipe every prior document,
        # transaction, individual, and on-disk PDF before processing.
        if request.form.get('reset_first') == '1':
            removed = _wipe_all_user_data(current_user.id)
            if removed > 0:
                flash(
                    f'Cleared {removed} previous document(s) and all related '
                    f'transactions before processing this batch.',
                    'info'
                )

        processed_count = 0
        error_count     = 0

        for file in files:
            if file.filename == '':
                continue

            if not allowed_file(file.filename):
                flash(f'"{file.filename}" rejected — only PDF files are accepted.', 'warning')
                error_count += 1
                continue

            original_name = secure_filename(file.filename)

            # Per-filename dedup (replace prior copy of this exact file)
            _remove_duplicate_document(original_name, current_user.id)

            unique_name = f"{uuid.uuid4().hex}.pdf"
            user_dir    = get_user_upload_dir(current_user.id)
            filepath    = user_dir / unique_name
            file.save(str(filepath))

            doc = Document(
                filename=unique_name, original_name=original_name,
                file_path=str(filepath), document_type='other',
                processing_status='pending', user_id=current_user.id,
            )
            db.session.add(doc)
            db.session.flush()

            try:
                doc.processing_status = 'processing'
                db.session.commit()

                parsed = process_document_file(str(filepath), original_name)

                if parsed.get('error'):
                    doc.processing_status = 'failed'
                    flash(f'Error processing "{original_name}": {parsed["error"]}', 'danger')
                    error_count += 1
                    db.session.commit()
                    continue

                individual = _resolve_individual(parsed.get('account_holder'), current_user.id)
                doc.individual_id  = individual.id
                doc.document_type  = parsed.get('document_type', 'other')
                doc.account_holder = parsed.get('account_holder')
                doc.bank_name      = parsed.get('bank_name')

                txn_count = 0
                for txn in parsed.get('transactions', []):
                    txn_date = date.today()
                    if txn.get('date'):
                        from datetime import datetime as dt
                        for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
                            try:
                                txn_date = dt.strptime(str(txn['date']), fmt).date()
                                break
                            except ValueError:
                                continue

                    category_name = txn.get('category', 'Other')
                    cat = Category.query.filter_by(name=category_name).first()
                    if not cat:
                        cat = Category.query.filter(
                            Category.name.ilike(f'%{category_name}%')
                        ).first()

                    transaction = Transaction(
                        title         = txn.get('description', 'Document Import')[:100],
                        amount        = float(txn.get('amount', 0)),
                        type          = txn.get('type', 'expense'),
                        date          = txn_date,
                        notes         = f"Imported from: {original_name}",
                        user_id       = current_user.id,
                        category_id   = cat.id if cat else None,
                        document_id   = doc.id,
                        individual_id = individual.id,
                    )
                    db.session.add(transaction)
                    txn_count += 1

                doc.total_imported    = txn_count
                doc.processing_status = 'completed'

                if txn_count > 0:
                    processed_count += 1
                    flash(
                        f'Imported {txn_count} transactions from "{original_name}" '
                        f'→ assigned to {individual.name}',
                        'success'
                    )
                else:
                    flash(f'No transactions found in "{original_name}"', 'info')

            except Exception as e:
                logger.exception(f"Document processing failed for {original_name}")
                doc.processing_status = 'failed'
                flash(f'Error processing "{original_name}": {str(e)}', 'danger')
                error_count += 1

            db.session.commit()

        return redirect(url_for('upload.upload_documents'))

    # ── GET: show recent uploads + summary ──────────────────────────────
    recent_docs = (
        Document.query
        .filter_by(user_id=current_user.id)
        .order_by(Document.uploaded_at.desc())
        .limit(20)
        .all()
    )

    total_income = sum(
        t.amount for t in Transaction.query.filter_by(
            user_id=current_user.id, type='income'
        ).all()
    )
    total_expense = sum(
        t.amount for t in Transaction.query.filter_by(
            user_id=current_user.id, type='expense'
        ).all()
    )

    csrf = form.csrf_token.current_token if hasattr(form, 'csrf_token') else ''
    return page_upload(csrf, recent_docs, round(total_income, 2), round(total_expense, 2), current_user)


@upload.route('/document/<int:id>')
@login_required
def document_detail(id):
    doc = Document.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    transactions = (
        Transaction.query
        .filter_by(user_id=current_user.id, document_id=doc.id)
        .order_by(Transaction.date.desc())
        .all()
    )
    return page_document_detail(doc, transactions, '', current_user)


@upload.route('/document/<int:id>/delete', methods=['POST'])
@login_required
def delete_document(id):
    doc = Document.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    Transaction.query.filter_by(user_id=current_user.id, document_id=doc.id).delete()
    try:
        if doc.file_path and os.path.exists(doc.file_path):
            os.remove(doc.file_path)
    except Exception as e:
        logger.warning(f"Could not delete file {doc.file_path}: {e}")

    individual_id = doc.individual_id
    original_name = doc.original_name
    db.session.delete(doc)
    db.session.commit()

    if individual_id:
        remaining = Document.query.filter_by(
            user_id=current_user.id, individual_id=individual_id
        ).count()
        if remaining == 0:
            ind = db.session.get(Individual, individual_id)
            if ind and ind.user_id == current_user.id:
                db.session.delete(ind)
                db.session.commit()
                logger.info(f"Removed orphan Individual #{individual_id}")

    flash(f'Document "{original_name}" and its transactions have been deleted.', 'info')
    return redirect(url_for('upload.upload_documents'))
