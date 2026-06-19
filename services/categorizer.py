"""
services/categorizer.py — Rule-Based + AI Transaction Categorizer
------------------------------------------------------------------
Maps transaction descriptions to one of our 15 pre-seeded Category names.

Phase 7 fix:
  Bank statements from this project's sample data use Indian household
  income terms like "Husband Allowance", "Pocket Money", "Tuition",
  "Business Deposit" that weren't in the rule list. Without those, EVERY
  credit line fell through to 'Other' (and worse, was being typed as
  'expense' by the parser — see services/financial_parser.py for that
  half of the fix). Result: dashboard income KPI stayed at ₹0.

  Added the missing keywords to Salary / Investment / Gift / Business.
"""

import logging

logger = logging.getLogger(__name__)

# Try to import HuggingFace client (optional — graceful fallback if no key)
try:
    from services.hugging_face import categorize_with_ai
    HF_AVAILABLE = True
except (ImportError, Exception):
    HF_AVAILABLE = False


# ── Category → keywords ──────────────────────────────────────────────────
# Keywords are matched case-insensitively against the full description.
# Order matters: first match wins, so put more specific rules first.
#
# NOTE: 'allowance', 'pocket money', 'tuition', 'husband allowance' added
# to fix the Mother/Father/Son statement miscategorisation bug.
RULES: dict[str, list[str]] = {
    # ── Income ──────────────────────────────────────────────────────────
    'Salary': [
        'salary', 'sal credit', 'salry', 'payroll', 'stipend',
        'wages', 'remuneration', 'monthly pay',
        # NEW in Phase 7 — household income flow names
        'husband allowance', 'wife allowance', 'monthly allowance',
        'tuition fee received', 'tuition received', 'tuition income',
        'part time', 'part-time', 'parttime',
    ],
    'Freelance': [
        'freelance', 'upwork', 'fiverr', 'toptal', 'project payment',
        'consultancy fee', 'professional fee', 'service charge received',
    ],
    'Investment': [
        'dividend', 'fd interest', 'fixed deposit int', 'rd maturity',
        'mutual fund redemption', 'zerodha', 'groww', 'smallcase',
        'interest credit', 'interest credited', 'nse', 'bse', 'ipo refund',
        # NEW in Phase 7
        'business deposit', 'business revenue',
    ],
    'Gift': [
        # Pocket money & allowances usually come from family — treat as gift income
        'pocket money', 'allowance', 'gift received', 'gift', 'birthday',
    ],
    # ── Expenses ────────────────────────────────────────────────────────
    'Food & Dining': [
        'swiggy', 'zomato', 'uber eat', 'restaurant', 'cafe', 'coffee',
        'domino', 'pizza', 'burger', 'mcdonald', 'kfc', 'subway',
        'dunkin', 'starbucks', 'barbeque', 'dhaba', 'food', 'bakery',
        'canteen', 'mess', 'biryani', 'snacks',
    ],
    'Transportation': [
        'uber', 'ola', 'rapido', 'petrol', 'fuel', 'diesel',
        'irctc', 'indian rail', 'metro', 'bus', 'toll', 'fastag',
        'parking', 'cab', 'taxi', 'auto rickshaw', 'bpcl', 'indian oil',
        'hpc', 'shell petrol',
    ],
    'Shopping': [
        'amazon', 'flipkart', 'myntra', 'ajio', 'nykaa', 'meesho',
        'reliance retail', 'dmart', 'big bazaar', 'tata cliq',
        'snapdeal', 'shopping', 'mall', 'retail',
        # NEW in Phase 7 — groceries treated as shopping for now
        'groceries', 'bigbasket',
    ],
    'Healthcare': [
        'pharmacy', 'medical', 'hospital', 'clinic', 'doctor',
        'apollo', 'medplus', 'netmeds', 'pharmeasy', '1mg',
        'healthkart', 'diagnostic', 'lab test', 'nursing home',
    ],
    'Entertainment': [
        'netflix', 'spotify', 'hotstar', 'prime video', 'youtube premium',
        'bookmyshow', 'pvr', 'inox', 'movie', 'gaming', 'steam',
        'disney', 'zee5', 'sonyliv',
        # NEW in Phase 7
        'online games', 'hobby',
    ],
    'Utilities': [
        'electricity', 'recharge', 'jio', 'airtel', 'vodafone', ' vi ',
        'bsnl', 'postpaid', 'internet', 'broadband', 'dth', 'tata sky',
        'dish tv', 'water bill', 'gas bill', 'lpg', 'bbps', 'bill pay',
        # NEW in Phase 7
        'electricity bill',
    ],
    'Rent': [
        'rent', 'house rent', 'flat rent', 'rental', 'lease',
        'accommodation', ' pg ', 'hostel fee',
        # NEW in Phase 7 — insurance and loans grouped here for household view
        'insurance premium', 'insurance', 'emi', 'home loan',
    ],
    'Education': [
        'udemy', 'coursera', 'unacademy', 'byju', 'vedantu',
        'college fee', 'school fee', 'tuition fee', 'library', 'exam fee',
        'institute', 'university fee',
        # NEW in Phase 7
        'school fees', 'college canteen', 'bus pass',
    ],
    'Travel': [
        'makemytrip', 'cleartrip', 'goibibo', 'yatra', 'oyo',
        'flight', 'air india', 'indigo', 'spicejet', 'vistara',
        'akasa', 'booking.com', 'hotel booking',
    ],
    'Other': [],   # catch-all — always matches last
}


# Map AI categorizer output strings → canonical Category names
_AI_CATEGORY_MAP = {
    'food': 'Food & Dining', 'dining': 'Food & Dining',
    'restaurant': 'Food & Dining', 'grocery': 'Food & Dining',
    'groceries': 'Food & Dining',
    'transport': 'Transportation', 'transportation': 'Transportation',
    'fuel': 'Transportation', 'travel': 'Travel',
    'shopping': 'Shopping', 'retail': 'Shopping',
    'medical': 'Healthcare', 'health': 'Healthcare',
    'healthcare': 'Healthcare', 'pharmacy': 'Healthcare',
    'entertainment': 'Entertainment', 'movie': 'Entertainment',
    'games': 'Entertainment',
    'utilities': 'Utilities', 'utility': 'Utilities',
    'bill': 'Utilities', 'electricity': 'Utilities',
    'rent': 'Rent', 'housing': 'Rent',
    'education': 'Education', 'school': 'Education', 'tuition': 'Education',
    'salary': 'Salary', 'income': 'Salary',
    'freelance': 'Freelance',
    'investment': 'Investment', 'dividend': 'Investment',
    'interest': 'Investment',
    'business': 'Business',
    'gift': 'Gift', 'allowance': 'Gift', 'pocket money': 'Gift',
    'other': 'Other',
}


def categorize(description: str, use_ai_fallback: bool = True) -> str:
    """
    Return the best-matching category name for a transaction description.

    Strategy:
      1. Fast keyword-based rule matching.
      2. If still 'Other' and HF API is available, ask Mistral-7B.
      3. Final fallback: 'Other'.
    """
    if not description or not description.strip():
        return 'Other'

    desc_lower = description.lower()

    # ── Pass 1: Rule-based matching ────────────────────────────────────
    for category, keywords in RULES.items():
        if category == 'Other':
            continue
        if any(kw in desc_lower for kw in keywords):
            return category

    # ── Pass 2: HF API fallback ────────────────────────────────────────
    if use_ai_fallback and HF_AVAILABLE:
        try:
            ai_category = categorize_with_ai(description)
            if ai_category:
                ai_lower = ai_category.lower().strip()
                if ai_lower in _AI_CATEGORY_MAP:
                    return _AI_CATEGORY_MAP[ai_lower]
                for key, cat in _AI_CATEGORY_MAP.items():
                    if key in ai_lower or ai_lower in key:
                        return cat
                for cat_name in RULES:
                    if cat_name.lower() in ai_lower or ai_lower in cat_name.lower():
                        return cat_name
        except Exception as e:
            logger.warning(f'HuggingFace categorization failed for "{description}": {e}')

    return 'Other'


def add_rule(category: str, keyword: str) -> None:
    """Teach the categorizer a new keyword at runtime (in-memory only)."""
    keyword = keyword.lower().strip()
    if category in RULES:
        if keyword not in RULES[category]:
            RULES[category].append(keyword)
    else:
        RULES[category] = [keyword]


def categorize_batch(descriptions: list[str], use_ai_fallback: bool = True) -> list[str]:
    return [categorize(desc, use_ai_fallback=use_ai_fallback) for desc in descriptions]


# ══════════════════════════════════════════════════════════
# DESCRIPTION → TYPE INFERENCE  (new in Phase 7)
# ══════════════════════════════════════════════════════════
# Used by services/financial_parser.py when a transaction line has
# no explicit "Dr"/"Cr" marker and lives in a multi-column layout.
# Without this, every line defaulted to 'expense' — which is why the
# dashboard's income KPI stayed at ₹0 in your testing.

_INCOME_DESC_HINTS = [
    'salary', 'wages', 'stipend', 'payroll', 'remuneration',
    'business deposit', 'business revenue',
    'dividend', 'interest credit', 'interest credited',
    'allowance', 'husband allowance', 'wife allowance', 'pocket money',
    'tuition received', 'tuition income', 'tuition fee received',
    'part time', 'part-time', 'parttime',
    'gift received', 'gift from',
    'refund', 'cashback', 'reward',
    'deposit by', 'credit from', 'received from',
    'fd maturity', 'rd maturity', 'matured',
]


def infer_type_from_description(description: str) -> str:
    """
    Return 'income' if the description contains any income hint,
    otherwise 'expense'. Used as a fallback when Dr/Cr markers
    are absent from the bank statement line.
    """
    if not description:
        return 'expense'
    desc_lower = description.lower()
    for hint in _INCOME_DESC_HINTS:
        if hint in desc_lower:
            return 'income'
    return 'expense'
