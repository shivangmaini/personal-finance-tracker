"""
services/financial_parser.py — Structured Financial Data Parser
---------------------------------------------------------------
Phase 7 fixes:
  1. Description-based type inference  When a transaction line has no
     explicit Dr/Cr marker AND no obvious 2-column layout (debit | credit),
     we look at the DESCRIPTION to decide income vs expense. Words like
     "Husband Allowance", "Business Deposit", "Dividend" now correctly
     route to income, fixing the ₹0 dashboard income bug.

  2. Amount regex unchanged — still rejects UPI reference numbers by
     requiring either Indian comma-formatting OR a decimal point.
"""
import re
from datetime import datetime, date

from services.document_classifier import classify_document, detect_account_holder
from services.categorizer import (
    categorize as rule_categorize,
    infer_type_from_description,
)

# ── Date parsing ───────────────────────────────────────────────────────────
_DATE_FORMATS = [
    '%d/%m/%Y', '%d-%m-%Y',
    '%d/%m/%y', '%d-%m-%y',
    '%Y-%m-%d', '%Y/%m/%d',
    '%d %b %Y', '%d %B %Y',
    '%m/%d/%Y', '%m-%d-%Y',
    '%d.%m.%Y', '%d.%m.%y',
]

_DATE_RES = [
    re.compile(r'\b(\d{2}[/\-]\d{2}[/\-]\d{4})\b'),
    re.compile(r'\b(\d{2}[/\-]\d{2}[/\-]\d{2})\b'),
    re.compile(r'\b(\d{2}\.\d{2}\.\d{4})\b'),
    re.compile(r'\b(\d{4}[/\-]\d{2}[/\-]\d{2})\b'),
    re.compile(
        r'\b(\d{2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|'
        r'Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})\b',
        re.IGNORECASE
    ),
]

# Amount regex — only matches comma-formatted (45,000) or decimal (450.00).
# Won't match plain integers like 123456789 (UPI references).
_AMOUNT_RE = re.compile(
    r'(?<!\d)('
    r'\d{1,3}(?:,\d{2,3})+(?:\.\d{1,2})?'
    r'|'
    r'\d{1,6}\.\d{2}'
    r')(?!\d)'
)

_DEBIT_RE  = re.compile(r'\b(dr|debit|dr\.|\-ve|withdrawal|w/d)\b',  re.IGNORECASE)
_CREDIT_RE = re.compile(r'\b(cr|credit|cr\.|\+ve|deposit|dep)\b',    re.IGNORECASE)

_SKIP_RE = re.compile(
    r'opening\s+balance|closing\s+balance|brought\s+forward|'
    r'carried\s+forward|statement\s+of|account\s+statement|'
    r'date\s+narration|date\s+description|transaction\s+date|'
    r'particulars|page\s+\d|summary|total\s+credit|'
    r'total\s+debit|previous\s+balance|current\s+balance|'
    r'available\s+balance|ledger\s+balance',
    re.IGNORECASE
)


def _parse_date(s: str):
    s = s.strip()
    for fmt in _DATE_FORMATS:
        try:
            d = datetime.strptime(s, fmt).date()
            if date(2000, 1, 1) <= d <= date.today():
                return d
        except ValueError:
            pass
    return None


def _parse_amount(s: str) -> float | None:
    try:
        return round(float(s.replace(',', '')), 2)
    except (ValueError, AttributeError):
        return None


def _find_date(line: str):
    for pat in _DATE_RES:
        m = pat.search(line)
        if m:
            d = _parse_date(m.group(1))
            if d:
                return d, m.end()
    return None, 0


def _find_amounts(line: str):
    results = []
    for m in _AMOUNT_RE.finditer(line):
        val = _parse_amount(m.group(1))
        if val and val > 0:
            results.append((val, m.start()))
    return results


def _detect_bank(text: str) -> str:
    tl = text.lower()
    bank_map = {
        'HDFC Bank':            ['hdfc'],
        'State Bank of India':  ['sbi', 'state bank of india', 'sbiintouch'],
        'ICICI Bank':           ['icici'],
        'Axis Bank':            ['axis bank'],
        'Kotak Mahindra Bank':  ['kotak'],
        'Punjab National Bank': ['pnb', 'punjab national'],
        'Bank of Baroda':       ['bank of baroda'],
        'Canara Bank':          ['canara bank'],
        'IndusInd Bank':        ['indusind'],
        'Yes Bank':             ['yes bank'],
        'IDFC First Bank':      ['idfc'],
        'Federal Bank':         ['federal bank'],
    }
    for bank, keys in bank_map.items():
        if any(k in tl for k in keys):
            return bank
    return 'Unknown Bank'


def _parse_transactions(text: str) -> list[dict]:
    """
    Parse transaction lines from raw text.

    For each line with a date + at least one financial amount, extract:
      date, description, amount, type (income/expense), category
    """
    transactions = []

    for raw_line in text.splitlines():
        line = raw_line.strip()

        if len(line) < 12 or _SKIP_RE.search(line):
            continue

        t_date, date_end = _find_date(line)
        if not t_date:
            continue

        amounts = _find_amounts(line)
        if not amounts:
            continue

        # ── Description (extract FIRST so we can use it for type inference) ─
        first_amount_pos = amounts[0][1]
        raw_desc = line[date_end:first_amount_pos].strip()
        description = re.sub(r'[|\-–_]{2,}', ' ', raw_desc)
        description = re.sub(r'\s{2,}', ' ', description).strip(' |-/')
        description = re.sub(r'\b(dr|cr)\b', '', description, flags=re.IGNORECASE).strip()

        if not description or len(description) < 2:
            description = 'Document Transaction'

        # ── Transaction type ─────────────────────────────────────────────
        # Priority:
        #   1. Explicit Dr/Cr/Debit/Credit markers in the original line.
        #   2. Description-based inference ("Allowance", "Deposit", etc.).
        #   3. Fall back to expense.
        is_debit  = bool(_DEBIT_RE.search(line))
        is_credit = bool(_CREDIT_RE.search(line))

        if is_debit and not is_credit:
            t_type = 'expense'
        elif is_credit and not is_debit:
            t_type = 'income'
        else:
            # No explicit marker — use the description.
            # This is the line that fixes the ₹0 income bug: words like
            # "Husband Allowance" or "Business Deposit" now route to income.
            t_type = infer_type_from_description(description)

        # ── Amount ───────────────────────────────────────────────────────
        # Heuristic for multi-column layouts:
        #   3+ amounts → debit | credit | balance → use second-to-last
        #   2 amounts  → transaction | balance    → use the first
        #   1 amount   → use it directly
        if len(amounts) >= 3:
            amount = amounts[-2][0]
        elif len(amounts) == 2:
            amount = amounts[0][0]
        else:
            amount = amounts[0][0]

        if not amount or amount <= 0:
            continue

        # Sanity: skip implausibly large amounts (likely a balance leak)
        if amount > 10_000_000:
            continue

        category = rule_categorize(description)

        transactions.append({
            'date':        t_date.isoformat(),
            'description': description[:100],
            'amount':      amount,
            'type':        t_type,
            'category':    category,
        })

    return transactions


def parse_document_text(text: str, original_filename: str = '') -> dict:
    """
    Parse raw text from any financial document into structured data.
    """
    if not text or not text.strip():
        return {
            'document_type': 'other',
            'account_holder': None,
            'bank_name': None,
            'transactions': [],
            'summary': {'total_income': 0.0, 'total_expense': 0.0},
            'error': 'No text content found in document',
        }

    classification  = classify_document(text)
    doc_type        = classification['document_type']
    account_holder  = detect_account_holder(text)
    bank_name       = _detect_bank(text)
    transactions    = _parse_transactions(text)

    total_income  = sum(t['amount'] for t in transactions if t['type'] == 'income')
    total_expense = sum(t['amount'] for t in transactions if t['type'] == 'expense')

    return {
        'document_type':             doc_type,
        'account_holder':            account_holder,
        'bank_name':                 bank_name,
        'transactions':              transactions,
        'summary': {
            'total_income':          round(total_income,  2),
            'total_expense':         round(total_expense, 2),
            'total_transactions':    len(transactions),
        },
        'classification_confidence': classification.get('confidence', 0),
    }


def parse_florence_output(florence_data: dict) -> dict:
    """Parse Florence-2 OCR output into standard structured format."""
    if not florence_data:
        return {
            'document_type': 'other', 'account_holder': None,
            'bank_name': None, 'transactions': [],
            'summary': {'total_income': 0.0, 'total_expense': 0.0},
        }

    raw_text = ''
    if isinstance(florence_data, list):
        for page in florence_data:
            raw_text += (page.get('text', '') if isinstance(page, dict) else str(page)) + '\n'
    elif isinstance(florence_data, dict):
        if florence_data.get('transactions'):
            return florence_data
        raw_text = florence_data.get('text', '')
    else:
        raw_text = str(florence_data)

    return parse_document_text(raw_text)
