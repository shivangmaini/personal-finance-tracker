"""
services/document_classifier.py — Document Type Classifier
------------------------------------------------------------
Uses content analysis to determine the type of uploaded financial document.
Supports: bank_statement, credit_card, bill, receipt, other

Pipeline:
  1. Extract raw text from the document (pdfplumber for PDFs, or use raw OCR text)
  2. Analyse keywords and patterns to classify the document type
  3. Return the detected type and confidence score
"""
import re

# ── Classification rules ───────────────────────────────────────────────────
# Each document type has a list of (keyword_pattern, weight) tuples.
# The type with the highest total score wins.

_CLASSIFICATION_RULES: dict[str, list[tuple[str, int]]] = {
    'bank_statement': [
        (r'bank\s+statement',            10),
        (r'account\s+statement',         10),
        (r'statement\s+of\s+account',    10),
        (r'opening\s+balance',            8),
        (r'closing\s+balance',            8),
        (r'brought\s+forward',            6),
        (r'carried\s+forward',            6),
        (r'transaction\s+details',        5),
        (r'deposit',                      3),
        (r'withdrawal',                   3),
        (r'cr\s*$',                       3),
        (r'dr\s*$',                       3),
        (r'chq\.?\s*no',                 4),
        (r'cheque\s+number',             4),
        (r'narration',                    4),
        (r'ref\s*\#',                    3),
        (r'hdfc\s+bank',                  8),
        (r'sbi|state\s+bank',             8),
        (r'icici',                        8),
        (r'axis\s+bank',                  8),
        (r'kotak',                        8),
    ],
    'credit_card': [
        (r'credit\s+card',               10),
        (r'card\s+statement',            10),
        (r'payment\s+due\s+date',        8),
        (r'minimum\s+amount\s+due',      8),
        (r'available\s+credit',           6),
        (r'credit\s+limit',               6),
        (r'outstanding\s+amount',         8),
        (r'card\s+number',                5),
        (r'statement\s+date',             5),
        (r'payment\s+due',                5),
        (r'reward\s+points',              4),
        (r'interest\s+rate',              3),
        (r'annual\s+fee',                 3),
        (r'foreign\s+currency',           3),
        (r'visa|mastercard|amex|rupay',   6),
    ],
    'bill': [
        (r'bill\s*[#:]',                  8),
        (r'invoice\s*[#:]',               8),
        (r'amount\s+due',                 6),
        (r'due\s+date',                   6),
        (r'electricity|power\s+bill',     8),
        (r'water\s+bill',                 8),
        (r'gas\s+bill|lpg',               8),
        (r'telephone|phone\s+bill',       8),
        (r'internet\s+bill|broadband',    8),
        (r'mobile\s+recharge',            6),
        (r'connection\s+number',          4),
        (r'meter\s+number',               5),
        (r'billing\s+period',             5),
        (r'previous\s+balance',           4),
        (r'current\s+charges',            4),
    ],
    'receipt': [
        (r'receipt\s*[#:]',               8),
        (r'total\s+amount',               5),
        (r'gst\s+in',                     6),
        (r'gst\s+number',                 6),
        (r'cgst|sgst|igst',               6),
        (r'hsn\s+code',                   5),
        (r'sac\s+code',                   5),
        (r'tax\s+invoice',                6),
        (r'bill\s+to',                    4),
        (r'ship\s+to',                    3),
        (r'payment\s+mode',               3),
        (r'cash\s+memo',                  5),
        (r'thank\s+you.*visit',           3),
        (r'store\s+copy|customer\s+copy', 3),
        (r'mrp|max\.?\s*retail',          3),
    ],
}

# Catch-all for income-specific patterns
_INCOME_PATTERNS = [
    r'salary', r'payroll', r'stipend', r'dividend',
    r'freelance', r'consultancy', r'business\s+revenue',
    r'interest\s+credited', r'rent\s+received',
]


def classify_document(text: str) -> dict:
    """
    Detect document type from the extracted text content.

    Returns:
        {
            'document_type': str,   # 'bank_statement', 'credit_card', 'bill', 'receipt', 'other'
            'confidence': float,    # 0.0 to 1.0
            'scores': dict,         # per-type scores for debugging
        }
    """
    text_lower = text.lower()
    scores = {}

    for doc_type, patterns in _CLASSIFICATION_RULES.items():
        total = 0
        for pattern, weight in patterns:
            if re.search(pattern, text_lower):
                total += weight
        scores[doc_type] = total

    # Check for income indicators
    income_score = sum(10 for pat in _INCOME_PATTERNS if re.search(pat, text_lower))

    # Determine winner
    if not scores or max(scores.values()) == 0:
        return {
            'document_type': 'other',
            'confidence': 0.0,
            'scores': scores,
        }

    best_type = max(scores, key=scores.get)
    best_score = scores[best_type]

    # If income patterns dominate and it's not clearly a statement, mark as receipt/other
    if income_score > best_score and best_type not in ('bank_statement', 'credit_card'):
        pass  # keep the type as classified

    # Calculate confidence as ratio of best score to sum of all scores
    total_score = sum(scores.values())
    confidence = round(best_score / total_score, 2) if total_score > 0 else 0.0

    return {
        'document_type': best_type,
        'confidence': confidence,
        'scores': scores,
    }


def detect_account_holder(text: str) -> str | None:
    """Extract account holder name from document text."""
    patterns = [
        re.compile(r'account\s+holder\s*[:–\-]\s*([A-Z][A-Za-z\s\.]{2,50})',  re.IGNORECASE),
        re.compile(r'customer\s+name\s*[:–\-]\s*([A-Z][A-Za-z\s\.]{2,50})',   re.IGNORECASE),
        re.compile(r'a/c\s+name\s*[:–\-]\s*([A-Z][A-Za-z\s\.]{2,50})',        re.IGNORECASE),
        re.compile(r'name\s*[:–]\s*([A-Z][A-Za-z\s\.]{2,50})',                re.IGNORECASE),
        re.compile(r'dear\s+(?:mr\.?|ms\.?|mrs\.?)?\s*([A-Z][A-Za-z\s\.]{2,50})', re.IGNORECASE),
    ]
    for pat in patterns:
        m = pat.search(text)
        if m:
            name = m.group(1).strip().rstrip('.,')
            if 3 < len(name) < 60:
                return name
    return None
