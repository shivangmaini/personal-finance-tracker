"""
routes/main.py — Dashboard Blueprint + Chart Data API
-------------------------------------------------------
Phase 7 additions:
  • Reads ?individual=ID query param (alongside ?month=YYYY-MM).
    Empty/all/0 → Consolidated Family View (all individuals).
  • Every KPI, chart, and transaction list filters by both params.
  • Builds a list of detected individuals for the dropdown.

Phase 7 BUG FIX — "everything shows ₹0":
  Before:
    • Default month = today's calendar month (June 2026).
    • Dropdown = last 24 calendar months from today.
  Symptom:
    PDFs from 2024–2025 imported correctly, but the dashboard always
    landed on June 2026 → no transactions in that month → KPIs ₹0,
    charts empty, "Mother Balance" worked only because it sums all-time.
  Fix:
    • Default month = the LATEST month that actually has transactions
      for the current scope (individual or family).
    • Dropdown lists every month that has data for the current scope,
      PLUS the calendar's current month — never showing months with no
      data and no relevance.
  Result:
    Whatever PDFs you upload, the dashboard always opens on a month
    that contains real numbers. Empty fields are no longer possible
    unless the entire DB is empty.
"""
import calendar
from datetime import date, datetime
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from sqlalchemy import func, case
from extensions import db
from models import Transaction, Category, Document, Individual

main = Blueprint('main', __name__)


# ── Query-param parsers ──────────────────────────────────────────────────

def _parse_individual_id() -> int | None:
    """?individual=N → int, or None for Consolidated Family View."""
    raw = request.args.get('individual', '').strip()
    if not raw or raw in ('all', '0'):
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _months_with_data(user_id: int, individual_id: int | None) -> list[date]:
    """
    Return sorted list of months (as 1st-of-month dates) that contain
    at least one transaction for the given scope.

    Used both for picking the default month AND for populating the
    dropdown — so every option in the dropdown is guaranteed to show
    real data when chosen.
    """
    q = (
        db.session.query(func.strftime('%Y-%m', Transaction.date).label('mk'))
        .filter(Transaction.user_id == user_id)
    )
    if individual_id is not None:
        q = q.filter(Transaction.individual_id == individual_id)

    keys = sorted({row.mk for row in q.distinct().all() if row.mk})
    out = []
    for k in keys:
        try:
            y, m = map(int, k.split('-'))
            out.append(date(y, m, 1))
        except (ValueError, AttributeError):
            continue
    return out


def _parse_month(user_id: int, individual_id: int | None) -> date:
    """
    Resolve the month to display.

    Priority:
      1. ?month=YYYY-MM if explicitly provided (and valid)
      2. The LATEST month that has transaction data for this scope
      3. Today's calendar month (fallback if DB is empty)
    """
    # 1. Explicit override from URL
    raw = request.args.get('month', '').strip()
    if raw:
        try:
            return datetime.strptime(raw, '%Y-%m').date().replace(day=1)
        except ValueError:
            pass

    # 2. Latest month with actual data
    months = _months_with_data(user_id, individual_id)
    if months:
        return months[-1]

    # 3. Empty DB → today
    return date.today().replace(day=1)


def _month_range(first):
    _, last = calendar.monthrange(first.year, first.month)
    return first, date(first.year, first.month, last)


def _shift_month(d, n):
    month, year = d.month + n, d.year
    while month <= 0:
        month += 12
        year -= 1
    while month > 12:
        month -= 12
        year += 1
    return date(year, month, 1)


def _scoped_query(individual_id: int | None):
    """Transaction query already filtered to this user (+ optional individual)."""
    q = Transaction.query.filter_by(user_id=current_user.id)
    if individual_id is not None:
        q = q.filter_by(individual_id=individual_id)
    return q


# ══════════════════════════════════════════════════════════
# DASHBOARD
# ══════════════════════════════════════════════════════════
@main.route('/')
@main.route('/dashboard')
@login_required
def dashboard():
    today          = date.today()
    selected_indiv = _parse_individual_id()
    # ↑ resolve individual FIRST so _parse_month can scope to that person
    selected       = _parse_month(current_user.id, selected_indiv)
    m_start, m_end = _month_range(selected)

    # ── KPIs (filtered by individual if one is selected) ────────────────
    base_q = _scoped_query(selected_indiv)

    monthly_income = base_q.with_entities(func.sum(Transaction.amount)).filter(
        Transaction.type == 'income',
        Transaction.date.between(m_start, m_end)
    ).scalar() or 0

    monthly_expense = base_q.with_entities(func.sum(Transaction.amount)).filter(
        Transaction.type == 'expense',
        Transaction.date.between(m_start, m_end)
    ).scalar() or 0

    all_income = base_q.with_entities(func.sum(Transaction.amount)).filter(
        Transaction.type == 'income'
    ).scalar() or 0

    all_expense = base_q.with_entities(func.sum(Transaction.amount)).filter(
        Transaction.type == 'expense'
    ).scalar() or 0

    # ── Month navigation ────────────────────────────────────────────────
    prev_month = _shift_month(selected, -1).strftime('%Y-%m')
    next_month = _shift_month(selected, +1).strftime('%Y-%m')
    is_current = selected >= today.replace(day=1)

    # ── Month dropdown — ONLY months that have real data for this scope ─
    # Plus the current calendar month, so the user can navigate to "today"
    # even if they haven't uploaded anything for it yet.
    data_months = _months_with_data(current_user.id, selected_indiv)
    today_first = today.replace(day=1)
    all_months = set(data_months)
    all_months.add(today_first)
    sorted_months = sorted(all_months, reverse=True)   # newest first in dropdown

    month_options = [
        {
            'value':    m.strftime('%Y-%m'),
            'label':    m.strftime('%B %Y'),
            'selected': m == selected,
        }
        for m in sorted_months
    ]

    # ── Individual dropdown options ─────────────────────────────────────
    individuals = (
        Individual.query
        .filter_by(user_id=current_user.id)
        .order_by(Individual.name)
        .all()
    )
    individual_options = [
        {'value': 'all', 'label': 'Consolidated Family View',
         'selected': selected_indiv is None}
    ]
    for ind in individuals:
        individual_options.append({
            'value':    str(ind.id),
            'label':    ind.name,
            'selected': selected_indiv == ind.id,
        })

    # Label for the currently-selected scope (used in card titles)
    if selected_indiv is None:
        scope_label = 'Family View'
    else:
        sel_ind = next((i for i in individuals if i.id == selected_indiv), None)
        scope_label = sel_ind.name if sel_ind else 'Individual'

    # ── Recent transactions for selected month (filtered) ───────────────
    month_transactions = (
        base_q.filter(Transaction.date.between(m_start, m_end))
              .order_by(Transaction.date.desc(), Transaction.created_at.desc())
              .limit(10)
              .all()
    )

    # ── Document analytics — list per document, scoped ──────────────────
    doc_q = Document.query.filter_by(user_id=current_user.id)
    if selected_indiv is not None:
        doc_q = doc_q.filter_by(individual_id=selected_indiv)
    documents = doc_q.order_by(Document.uploaded_at.desc()).all()

    doc_analytics        = []
    doc_transactions_map = {}

    for doc in documents:
        doc_txns = (
            Transaction.query
            .filter_by(user_id=current_user.id, document_id=doc.id)
            .order_by(Transaction.date.desc())
            .all()
        )
        doc_transactions_map[doc.id] = doc_txns

        doc_inc = sum(t.amount for t in doc_txns if t.type == 'income')
        doc_exp = sum(t.amount for t in doc_txns if t.type == 'expense')

        cat_totals = {}
        for t in doc_txns:
            if t.type == 'expense':
                cat_name = t.category.name if t.category else 'Other'
                cat_totals[cat_name] = cat_totals.get(cat_name, 0) + t.amount

        doc_analytics.append({
            'id':             doc.id,
            'name':           doc.original_name,
            'doc_type':       doc.document_type or 'other',
            'account_holder': doc.account_holder or 'Unknown',
            'bank_name':      doc.bank_name or '—',
            'status':         doc.processing_status,
            'txn_count':      doc.total_imported,
            'income':         round(doc_inc, 2),
            'expense':        round(doc_exp, 2),
            'net':            round(doc_inc - doc_exp, 2),
            'individual':     doc.individual.name if doc.individual else 'Unassigned',
            'categories':     [
                {'name': k, 'total': round(v, 2)}
                for k, v in sorted(cat_totals.items(), key=lambda x: -x[1])
            ],
        })

    stats = {
        # KPIs
        'total_balance':       all_income - all_expense,
        'monthly_income':      monthly_income,
        'monthly_expense':     monthly_expense,
        'net_monthly':         monthly_income - monthly_expense,
        # Month selector
        'selected_month':      selected.strftime('%Y-%m'),
        'current_month_label': selected.strftime('%B %Y'),
        'prev_month':          prev_month,
        'next_month':          next_month,
        'is_current_month':    is_current,
        'month_options':       month_options,
        # Individual selector  (NEW in Phase 7)
        'selected_individual': selected_indiv,
        'individual_options':  individual_options,
        'scope_label':         scope_label,
        # Tables
        'month_transactions':     month_transactions,
        'doc_analytics':          doc_analytics,
        'doc_transactions_map':   doc_transactions_map,
        'total_documents':        len(documents),
    }

    from renderer import page_dashboard
    return page_dashboard(current_user, stats)


# ══════════════════════════════════════════════════════════
# CHART DATA API  (now also accepts ?individual=)
# ══════════════════════════════════════════════════════════
@main.route('/api/chart-data')
@login_required
def chart_data():
    selected_indiv = _parse_individual_id()
    selected       = _parse_month(current_user.id, selected_indiv)
    today_first    = date.today().replace(day=1)

    # Bar chart base query — filtered to user (and optionally individual)
    q = (
        db.session.query(
            func.strftime('%Y-%m', Transaction.date).label('month_key'),
            func.sum(case((Transaction.type == 'income',  Transaction.amount), else_=0)).label('income'),
            func.sum(case((Transaction.type == 'expense', Transaction.amount), else_=0)).label('expense'),
        )
        .filter(Transaction.user_id == current_user.id)
    )
    if selected_indiv is not None:
        q = q.filter(Transaction.individual_id == selected_indiv)

    rows = (
        q.group_by(func.strftime('%Y-%m', Transaction.date))
         .order_by(func.strftime('%Y-%m', Transaction.date))
         .all()
    )

    if rows:
        y0, m0   = map(int, rows[0].month_key.split('-'))
        start    = date(y0, m0, 1)
        # End on the LATEST data month (or today, whichever is later)
        y1, m1   = map(int, rows[-1].month_key.split('-'))
        end      = date(y1, m1, 1)
        if today_first > end:
            end = today_first
        by_month = {r.month_key: r for r in rows}
    else:
        # Empty DB → show a 6-month window ending today
        start    = _shift_month(today_first, -5)
        end      = today_first
        by_month = {}

    monthly = []
    m = start
    while m <= end:
        key = m.strftime('%Y-%m')
        row = by_month.get(key)
        monthly.append({
            'month':    m.strftime('%b %Y'),
            'income':   round(float(row.income),  2) if row else 0,
            'expense':  round(float(row.expense), 2) if row else 0,
            'selected': m == selected,
        })
        m = _shift_month(m, 1)

    # ── Category breakdown for selected month (also scoped) ─────────────
    m_start, m_end = _month_range(selected)
    cat_q = (
        db.session.query(
            Category.name,
            func.sum(Transaction.amount).label('total')
        )
        .join(Transaction, Transaction.category_id == Category.id)
        .filter(
            Transaction.user_id == current_user.id,
            Transaction.type    == 'expense',
            Transaction.date.between(m_start, m_end)
        )
    )
    if selected_indiv is not None:
        cat_q = cat_q.filter(Transaction.individual_id == selected_indiv)

    cat_rows = (
        cat_q.group_by(Category.id)
             .order_by(func.sum(Transaction.amount).desc())
             .all()
    )

    return jsonify({
        'monthly':    monthly,
        'categories': [
            {'name': r.name, 'total': round(float(r.total), 2)}
            for r in cat_rows
        ],
    })
