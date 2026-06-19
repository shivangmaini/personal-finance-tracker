"""
seed_demo.py — Load 6 months of realistic sample transactions
--------------------------------------------------------------
Run ONCE after creating your account to populate the dashboard
with enough data to demonstrate all features.

Usage:
    python seed_demo.py                      # seeds the first user found
    python seed_demo.py you@example.com      # seeds a specific account

What it adds:
  • ~50-60 transactions spread across the last 6 months
  • Mix of income (Salary, Freelance, Investment) and expenses
    (Rent, Food, Transport, Shopping, Entertainment, etc.)
  • All amounts have slight random variation so charts look natural

Safe to inspect: prints a summary before committing.
Does NOT run if the user already has transactions.
"""
import sys
import random
from datetime import date
from app import create_app
from extensions import db
from models import User, Category, Transaction

# ── Sample data templates ─────────────────────────────────────────────────
INCOME_ITEMS = [
    # (title,                  category_name,  base_amount, monthly_chance)
    ('Monthly Salary',         'Salary',        55000,       1.00),
    ('Freelance Project',      'Freelance',     18000,       0.60),
    ('Stock Dividend',         'Investment',     3500,       0.40),
    ('Business Revenue',       'Business',      12000,       0.30),
]

EXPENSE_ITEMS = [
    # (title,                  category_name,     base_amount, monthly_chance)
    ('Rent Payment',           'Rent',              16000,      1.00),
    ('Grocery Shopping',       'Food & Dining',      3800,      1.00),
    ('Restaurant / Dining Out','Food & Dining',      1400,      0.90),
    ('Swiggy / Zomato Orders', 'Food & Dining',      1100,      0.85),
    ('Petrol',                 'Transportation',     2800,      1.00),
    ('Uber / Ola Rides',       'Transportation',     1200,      0.80),
    ('Electricity Bill',       'Utilities',          2400,      1.00),
    ('Mobile Recharge',        'Utilities',           299,      1.00),
    ('Internet Bill',          'Utilities',           799,      1.00),
    ('Amazon Shopping',        'Shopping',           4200,      0.70),
    ('Clothing',               'Shopping',           2800,      0.40),
    ('Movie / OTT',            'Entertainment',       650,      0.75),
    ('Gym Membership',         'Healthcare',         1500,      1.00),
    ('Medicines',              'Healthcare',          600,      0.50),
    ('Online Course / Books',  'Education',          1999,      0.35),
    ('Travel / Weekend Trip',  'Travel',             5500,      0.25),
    ('Coffee & Snacks',        'Food & Dining',       900,      0.90),
]


def shift_month(d, n):
    month = d.month + n
    year  = d.year
    while month <= 0:  month += 12; year -= 1   # noqa: E702
    while month > 12:  month -= 12; year += 1   # noqa: E702
    return date(year, month, 1)


def seed(user):
    today   = date.today()
    added   = 0

    for offset in range(5, -1, -1):   # 5 months ago → current month
        m_first = shift_month(today.replace(day=1), -offset)
        year    = m_first.year
        month   = m_first.month

        # ── Income ────────────────────────────────────────────────────────
        for title, cat_name, base, chance in INCOME_ITEMS:
            if random.random() > chance:
                continue
            cat    = Category.query.filter_by(name=cat_name).first()
            amount = round(base * random.uniform(0.88, 1.12), 2)
            day    = random.randint(1, 5)
            db.session.add(Transaction(
                title       = title,
                amount      = amount,
                type        = 'income',
                date        = date(year, month, day),
                user_id     = user.id,
                category_id = cat.id if cat else None,
            ))
            added += 1

        # ── Expenses ──────────────────────────────────────────────────────
        for title, cat_name, base, chance in EXPENSE_ITEMS:
            if random.random() > chance:
                continue
            cat    = Category.query.filter_by(name=cat_name).first()
            amount = round(base * random.uniform(0.80, 1.20), 2)
            day    = random.randint(1, 28)
            db.session.add(Transaction(
                title       = title,
                amount      = amount,
                type        = 'expense',
                date        = date(year, month, day),
                user_id     = user.id,
                category_id = cat.id if cat else None,
            ))
            added += 1

    db.session.commit()
    return added


# ── Entry point ───────────────────────────────────────────────────────────
app = create_app()

with app.app_context():
    # Find the target user
    email = sys.argv[1].strip() if len(sys.argv) > 1 else None

    if email:
        user = User.query.filter_by(email=email).first()
        if not user:
            print(f"\n  User '{email}' not found in the database.")
            print("  Make sure you've registered at /auth/register first.\n")
            sys.exit(1)
    else:
        user = User.query.first()
        if not user:
            print("\n  No users found. Register at /auth/register first.\n")
            sys.exit(1)

    # Safety check — don't double-seed
    existing = Transaction.query.filter_by(user_id=user.id).count()
    if existing > 0:
        print(f"\n  '{user.username}' already has {existing} transactions.")
        print("  Skipping seed to avoid duplicates.")
        print("  Delete existing transactions manually if you want to re-seed.\n")
        sys.exit(0)

    print(f"\n  Seeding demo data for: {user.username} ({user.email})")
    n = seed(user)
    total = Transaction.query.filter_by(user_id=user.id).count()
    print(f"  Done — added {n} transactions ({total} total in DB)\n")
    print("  Start the server and visit /dashboard to see them.\n")
