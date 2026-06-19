"""
diagnose.py — One-shot diagnostic for the dashboard data flow
--------------------------------------------------------------
Run this from the project root:
    python diagnose.py your@email.com

It will print:
  1. What's actually in the DB for this user
  2. The exact text pdfplumber extracts from Mother_Bank_Statement.pdf
  3. What parse_document_text() turns that into (transactions list)
  4. What the /api/chart-data endpoint would return

This is the truth — no more guessing.
"""
import sys
from datetime import date, datetime
from collections import Counter

from app import create_app
from extensions import db
from models import User, Individual, Document, Transaction, Category
from services.financial_parser import parse_document_text

app = create_app()


def section(title):
    print("\n" + "═" * 60)
    print("  " + title)
    print("═" * 60)


with app.app_context():
    email = sys.argv[1].strip() if len(sys.argv) > 1 else None

    if email:
        user = User.query.filter_by(email=email).first()
    else:
        user = User.query.first()

    if not user:
        print("No user found. Register first.")
        sys.exit(1)

    print(f"User: {user.username} ({user.email}) — id={user.id}")

    # ── 1. What's in the DB? ─────────────────────────────────────────
    section("1. INDIVIDUALS")
    inds = Individual.query.filter_by(user_id=user.id).all()
    for ind in inds:
        print(f"  #{ind.id}  {ind.name!r}")
    if not inds:
        print("  (none)")

    section("2. DOCUMENTS")
    docs = Document.query.filter_by(user_id=user.id).all()
    for d in docs:
        print(f"  #{d.id}  {d.original_name}  "
              f"individual_id={d.individual_id}  "
              f"holder={d.account_holder!r}  "
              f"status={d.processing_status}  "
              f"txns={d.total_imported}")
    if not docs:
        print("  (none)")

    section("3. TRANSACTIONS — overview")
    all_txns = Transaction.query.filter_by(user_id=user.id).all()
    print(f"  Total: {len(all_txns)}")
    income_txns  = [t for t in all_txns if t.type == 'income']
    expense_txns = [t for t in all_txns if t.type == 'expense']
    print(f"  Income:  {len(income_txns)}  total ₹{sum(t.amount for t in income_txns):.2f}")
    print(f"  Expense: {len(expense_txns)}  total ₹{sum(t.amount for t in expense_txns):.2f}")
    print(f"  Balance: ₹{sum(t.amount for t in income_txns) - sum(t.amount for t in expense_txns):.2f}")

    # ── Month distribution — THE KEY QUESTION ──────────────────────
    section("4. TRANSACTIONS — by month (this is the big one)")
    by_month = Counter()
    for t in all_txns:
        key = t.date.strftime('%Y-%m')
        by_month[key] += 1
    if by_month:
        for month_key in sorted(by_month.keys()):
            print(f"  {month_key}  →  {by_month[month_key]} transactions")
    else:
        print("  (no transactions)")

    today_month = date.today().strftime('%Y-%m')
    print(f"\n  Dashboard currently defaults to month: {today_month}")
    print(f"  Transactions in that month: {by_month.get(today_month, 0)}")
    if by_month.get(today_month, 0) == 0:
        print(f"  *** THIS IS WHY income/expense KPIs show ₹0. ***")
        print(f"  The DB has data, but none in {today_month}.")

    # ── 5. Sample transactions ────────────────────────────────────
    section("5. SAMPLE TRANSACTIONS (first 10)")
    for t in all_txns[:10]:
        ind_name = t.individual.name if t.individual else '—'
        cat_name = t.category.name if t.category else '—'
        print(f"  {t.date}  {t.type:7s}  ₹{t.amount:>10.2f}  "
              f"[{cat_name:20s}]  {ind_name:15s}  {t.title[:40]}")

    # ── 6. Categories ─────────────────────────────────────────────
    section("6. EXPENSE BREAKDOWN BY CATEGORY")
    cat_totals = Counter()
    for t in expense_txns:
        name = t.category.name if t.category else 'Other (no category)'
        cat_totals[name] += t.amount
    for cat, total in cat_totals.most_common():
        print(f"  {cat:25s}  ₹{total:.2f}")
    if not cat_totals:
        print("  (no expense transactions found — that's why pie chart is empty)")

    # ── 7. Re-parse Mother PDF to see what the parser actually outputs ─
    section("7. RE-PARSE Mother_Bank_Statement.pdf — RAW EXTRACTED TEXT")
    pdf_path = "uploads/Mother_Bank_Statement.pdf"
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            raw_text = ""
            for p in pdf.pages:
                raw_text += (p.extract_text(x_tolerance=3, y_tolerance=3) or "") + "\n"
        print(raw_text[:2000])
        if len(raw_text) > 2000:
            print(f"... [{len(raw_text)-2000} more chars]")
    except FileNotFoundError:
        print(f"  ✗ File not found: {pdf_path}")
        raw_text = ""
    except Exception as e:
        print(f"  ✗ pdfplumber error: {e}")
        raw_text = ""

    # ── 8. What parse_document_text returns ───────────────────────
    if raw_text:
        section("8. PARSED OUTPUT — first 15 transactions")
        parsed = parse_document_text(raw_text, "Mother_Bank_Statement.pdf")
        print(f"  Account holder: {parsed.get('account_holder')!r}")
        print(f"  Bank name:      {parsed.get('bank_name')!r}")
        print(f"  Total txns:     {len(parsed.get('transactions', []))}")
        print(f"  Income total:   ₹{parsed['summary']['total_income']:.2f}")
        print(f"  Expense total:  ₹{parsed['summary']['total_expense']:.2f}")
        print()
        for i, t in enumerate(parsed.get('transactions', [])[:15]):
            print(f"  {i+1:2d}. {t['date']}  {t['type']:7s}  "
                  f"₹{t['amount']:>10.2f}  [{t['category']:20s}]  {t['description'][:50]}")

    print("\n" + "═" * 60)
    print("  END OF DIAGNOSTIC")
    print("═" * 60)
    print()
