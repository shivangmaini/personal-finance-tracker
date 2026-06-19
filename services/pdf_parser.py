"""
services/pdf_parser.py — Bank Statement PDF Text Extractor & Parser
---------------------------------------------------------------------
Uses pdfplumber (lightweight, no GPU, no external deps beyond poppler)
to extract selectable text from digital bank statement PDFs.

Works with most Indian bank statement formats:
  HDFC, SBI, ICICI, Axis, Kotak, PNB, Canara, Bank of Baroda, IndusInd

Strategy:
  1. Extract raw text from every page with pdfplumber.
  2. Scan every line for a recognisable date pattern.
  3. On a line with a date, find amount(s) and a DR/CR marker.
  4. Extract the description as the text between the date and the first amount.
  5. Return structured dicts — the route then saves them as Transaction rows.

Limitations (acceptable for a college mini-project):
  • Scanned/image-only PDFs return an empty-text error (use OCR for those).
  • Complex multi-column layouts may parse incorrectly on some statement styles.
"""
import re
from datetime import datetime, date
from pathlib import Path

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False


# ── Date patterns ──────────────────────────────────────────────────────────
_DATE_RES = [
    re.compile(r'\b(\d{2}[/\-]\d{2}[/\-]\d{4})\b'),          # DD/MM/YYYY
    re.compile(r'\b(\d{2}[/\-]\d{2}[/\-]\d{2})\b'),           # DD/MM/YY
    re.compile(
        r'\b(\d{2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|'
        r'Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})\b',
        re.IGNORECASE
    ),                                                           # DD Mon YYYY
    re.compile(r'\b(\d{4}[/\-]\d{2}[/\-]\d{2})\b'),           # YYYY-MM-DD
]

_DATE_FMTS = [
    '%d/%m/%Y', '%d-%m-%Y',
    '%d/%m/%y', '%d-%m-%y',
    '%d %b %Y', '%d %B %Y',
    '%Y-%m-%d', '%Y/%m/%d',
]

# Matches amounts like 1,23,456.78 or 456.78 or 1234
_AMOUNT_RE = re.compile(
    r'(?<!\d)(\d{1,3}(?:,\d{2,3})*(?:\.\d{1,2})?|\d{4,}(?:\.\d{1,2})?)(?!\d)'
)

# Explicit debit/credit markers found in most Indian bank statements
_DEBIT_RE  = re.compile(r'\b(dr|debit|dr\.)\b',  re.IGNORECASE)
_CREDIT_RE = re.compile(r'\b(cr|credit|cr\.)\b', re.IGNORECASE)

# Lines to skip — headers, footers, running balance labels
_SKIP_RE = re.compile(
    r'opening\s+balance|closing\s+balance|brought\s+forward|'
    r'carried\s+forward|statement\s+of|account\s+statement|'
    r'date\s+narration|date\s+description|transaction\s+date|'
    r'particulars|balance|page\s+\d',
    re.IGNORECASE
)


# ── Helpers ────────────────────────────────────────────────────────────────

def _parse_date(s: str):
    s = s.strip()
    for fmt in _DATE_FMTS:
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
    """Return (date_object, match_end_index) or (None, 0)."""
    for pat in _DATE_RES:
        m = pat.search(line)
        if m:
            d = _parse_date(m.group(1))
            if d:
                return d, m.end()
    return None, 0


def _find_amounts(line: str):
    """Return list of (float, start_index) for all valid amounts in line."""
    results = []
    for m in _AMOUNT_RE.finditer(line):
        val = _parse_amount(m.group(1))
        if val and val > 0:
            results.append((val, m.start()))
    return results


# ── Bank detection ─────────────────────────────────────────────────────────
_BANK_MAP = {
    'HDFC Bank'             : ['hdfc'],
    'State Bank of India'   : ['sbi', 'state bank of india', 'sbiintouch'],
    'ICICI Bank'            : ['icici'],
    'Axis Bank'             : ['axis bank'],
    'Kotak Mahindra Bank'   : ['kotak'],
    'Punjab National Bank'  : ['pnb', 'punjab national'],
    'Bank of Baroda'        : ['bank of baroda'],
    'Canara Bank'           : ['canara bank'],
    'IndusInd Bank'         : ['indusind'],
    'Yes Bank'              : ['yes bank'],
    'IDFC First Bank'       : ['idfc'],
    'Federal Bank'          : ['federal bank'],
}

def _detect_bank(text: str) -> str:
    tl = text.lower()
    for bank, keys in _BANK_MAP.items():
        if any(k in tl for k in keys):
            return bank
    return 'Unknown Bank'


# ── Account holder detection ───────────────────────────────────────────────
_HOLDER_RES = [
    re.compile(r'account\s+holder\s*[:\-]?\s*([A-Z][A-Za-z\s\.]{2,40})',  re.IGNORECASE),
    re.compile(r'customer\s+name\s*[:\-]?\s*([A-Z][A-Za-z\s\.]{2,40})',   re.IGNORECASE),
    re.compile(r'a/c\s+name\s*[:\-]?\s*([A-Z][A-Za-z\s\.]{2,40})',        re.IGNORECASE),
    re.compile(r'name\s*[:\-]\s*([A-Z][A-Za-z\s\.]{2,40})',               re.IGNORECASE),
    re.compile(r'dear\s+(?:mr\.?|ms\.?|mrs\.?)?\s*([A-Z][A-Za-z\s\.]{2,30})', re.IGNORECASE),
]

def _detect_holder(text: str) -> str | None:
    for pat in _HOLDER_RES:
        m = pat.search(text)
        if m:
            name = m.group(1).strip().rstrip('.,')
            if 3 < len(name) < 60:
                return name
    return None


# ── Transaction parser ─────────────────────────────────────────────────────

def _parse_transactions(text: str) -> list[dict]:
    transactions = []

    for raw_line in text.splitlines():
        line = raw_line.strip()

        # Skip short or header lines
        if len(line) < 12 or _SKIP_RE.search(line):
            continue

        # Must contain a valid date
        t_date, date_end = _find_date(line)
        if not t_date:
            continue

        # Must contain at least one valid amount
        amounts = _find_amounts(line)
        if not amounts:
            continue

        # ── Transaction type ───────────────────────────────────────────
        is_debit  = bool(_DEBIT_RE.search(line))
        is_credit = bool(_CREDIT_RE.search(line))

        if is_debit and not is_credit:
            t_type = 'expense'
        elif is_credit and not is_debit:
            t_type = 'income'
        elif len(amounts) >= 2:
            # Two-column format: first non-zero column = debit, second = credit
            first_val,  first_pos  = amounts[0]
            second_val, second_pos = amounts[-1]
            # If the last amount appears well to the right, it might be balance
            # Use the second-to-last if three or more amounts (amount, amount, balance)
            if len(amounts) >= 3:
                second_val, second_pos = amounts[-2]
            if first_val and first_pos < second_pos:
                t_type = 'expense'   # debit column comes first
            else:
                t_type = 'income'
        else:
            t_type = 'expense'  # default fallback

        # ── Amount ────────────────────────────────────────────────────
        # Take the last "normal" amount — balance columns tend to be last
        amount = amounts[-1][0] if len(amounts) == 1 else amounts[-2][0] if len(amounts) >= 2 else amounts[0][0]
        if not amount or amount <= 0:
            continue

        # ── Description ───────────────────────────────────────────────
        first_amount_pos = amounts[0][1]
        raw_desc = line[date_end:first_amount_pos].strip()

        # Strip common noise characters
        description = re.sub(r'[|\-–_]{2,}', ' ', raw_desc)
        description = re.sub(r'\s{2,}', ' ', description).strip(' |-/')

        # Remove stray DR/CR markers from description
        description = re.sub(r'\b(dr|cr)\b', '', description, flags=re.IGNORECASE).strip()

        if not description or len(description) < 2:
            description = 'Bank Transaction'

        transactions.append({
            'date'       : t_date,
            'description': description[:100],
            'amount'     : amount,
            'type'       : t_type,
        })

    return transactions


# ── Public API ─────────────────────────────────────────────────────────────

def process_pdf(filepath: str) -> dict:
    """
    Extract and parse a bank statement PDF.

    Returns:
        {
          'account_holder': str | None,
          'bank_name':      str,
          'transactions':   list[dict],  # [{date, description, amount, type}]
          'error':          str | None,
        }
    """
    result = {
        'account_holder': None,
        'bank_name'     : 'Unknown Bank',
        'transactions'  : [],
        'error'         : None,
    }

    if not PDFPLUMBER_AVAILABLE:
        result['error'] = (
            'pdfplumber is not installed. '
            'Run: pip install pdfplumber'
        )
        return result

    if not Path(filepath).exists():
        result['error'] = f'File not found: {filepath}'
        return result

    try:
        full_text = ''
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text(x_tolerance=3, y_tolerance=3)
                if page_text:
                    full_text += page_text + '\n'

        if not full_text.strip():
            result['error'] = (
                'No selectable text found in this PDF. '
                'It may be a scanned document — only digital bank statements are supported.'
            )
            return result

        result['account_holder'] = _detect_holder(full_text)
        result['bank_name']      = _detect_bank(full_text)
        result['transactions']   = _parse_transactions(full_text)

    except Exception as exc:
        result['error'] = f'Failed to read PDF: {exc}'

    return result
