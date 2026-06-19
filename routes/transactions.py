"""
routes/transactions.py — Read-Only Transaction List (Phase 7)
---------------------------------------------------------------
Phase 7 removed manual transaction creation entirely. The dashboard
now only shows AI-imported transactions from uploaded PDFs.

What this file used to contain (and no longer does):
  • POST /transactions/add     — create manually
  • POST /transactions/edit/N  — modify a row
  • POST /transactions/delete/N — delete a row

What remains:
  • GET /transactions/         — paginated read-only list with type filter
"""
from flask import Blueprint, request
from flask_login import login_required, current_user
from models import Transaction
from renderer import page_transaction_list

transactions = Blueprint('transactions', __name__, url_prefix='/transactions')


@transactions.route('/')
@login_required
def index():
    page        = request.args.get('page', 1, type=int)
    type_filter = request.args.get('type', 'all')

    query = Transaction.query.filter_by(user_id=current_user.id)
    if type_filter in ('income', 'expense'):
        query = query.filter_by(type=type_filter)

    pagination = (
        query.order_by(Transaction.date.desc(), Transaction.created_at.desc())
             .paginate(page=page, per_page=20, error_out=False)
    )

    return page_transaction_list(pagination, type_filter, current_user)
