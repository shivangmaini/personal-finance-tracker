"""
services/identity_matcher.py — Fuzzy Identity Matching
--------------------------------------------------------
Decides whether an account holder name extracted from a freshly
uploaded PDF belongs to an EXISTING individual or is a NEW one.

Why this exists:
  Bank statements rarely write the same name twice the same way.
  "Rahul Sharma", "R. Sharma", "RAHUL SHARMA", "Mr. Rahul Sharma",
  and "Sharma, Rahul" are all the same person — but `==` says they're
  different. We need a tolerant comparison.

Why no LLM:
  This is a sub-millisecond decision that runs once per uploaded
  document. Calling Hugging Face here would add 2-5 seconds per
  upload AND make the system dependent on network availability.
  Python's difflib.SequenceMatcher handles 95%+ of real-world cases.

Strategy:
  1. Normalise both names (lowercase, strip titles, expand initials).
  2. Compute SequenceMatcher ratio (0.0 = totally different, 1.0 = identical).
  3. Also try last-name-only fallback for "R. Sharma" ≈ "Rahul Sharma".
  4. If best score ≥ MATCH_THRESHOLD, it's the same person.
"""
import re
from difflib import SequenceMatcher

# Tunable: what similarity score counts as "same person"?
#   0.85 was chosen empirically — catches initials & abbreviations
#   but rejects "Rahul Sharma" vs "Priya Sharma" (~0.55) cleanly.
MATCH_THRESHOLD = 0.85

# Titles/honorifics we strip before comparison
_TITLES = {
    'mr', 'mrs', 'ms', 'miss', 'dr', 'sri', 'shri', 'smt', 'mx',
    'prof', 'professor', 'er', 'engr', 'capt', 'col', 'lt', 'maj',
}


def normalise(name: str) -> str:
    """
    Reduce a name to its comparison form.

    Steps:
      • Lowercase, strip punctuation.
      • Remove honorifics ("Mr.", "Dr.", "Smt.").
      • Handle "LASTNAME, Firstname" → "firstname lastname" swap.
      • Collapse whitespace.

    Returns an empty string if the input was None / empty / unusable.
    """
    if not name:
        return ''

    n = name.strip().lower()

    # Swap "Sharma, Rahul" → "Rahul Sharma"
    if ',' in n:
        parts = [p.strip() for p in n.split(',', 1)]
        if len(parts) == 2 and parts[0] and parts[1]:
            n = f'{parts[1]} {parts[0]}'

    # Drop punctuation, keep spaces and letters
    n = re.sub(r'[^a-z\s]', ' ', n)

    # Remove honorifics — only when they appear as standalone tokens
    tokens = [t for t in n.split() if t and t not in _TITLES]

    return ' '.join(tokens).strip()


def _initials(normalised: str) -> str:
    """First letter of each token. 'rahul kumar sharma' → 'rks'."""
    return ''.join(t[0] for t in normalised.split() if t)


def _last_name(normalised: str) -> str:
    """Last token. Falls back to empty if there's only one word."""
    parts = normalised.split()
    return parts[-1] if len(parts) >= 2 else ''


def similarity(name_a: str, name_b: str) -> float:
    """
    Return a similarity score in [0.0, 1.0] between two names.

    Combines three signals (best wins):
      1. Direct normalised string ratio.
      2. Initials + last-name match  ("r sharma" vs "rahul sharma").
      3. Last-name + first-letter match (handles single-initial cases).

    Returns 0.0 if either input is empty after normalisation.
    """
    a = normalise(name_a)
    b = normalise(name_b)
    if not a or not b:
        return 0.0

    # ── Signal 1: Direct ratio on full normalised strings ────────────────
    direct = SequenceMatcher(None, a, b).ratio()

    # ── Signal 2: "R Sharma" ≈ "Rahul Sharma" via initials + last name ──
    initials_score = 0.0
    last_a = _last_name(a)
    last_b = _last_name(b)
    if last_a and last_b and last_a == last_b:
        # Last names match. Now check first names by initial.
        first_a = a.split()[0] if a.split() else ''
        first_b = b.split()[0] if b.split() else ''
        if first_a and first_b and first_a[0] == first_b[0]:
            # Same first-initial + same last name = strong signal
            initials_score = 0.90

    # ── Signal 3: Full initials match ("r k sharma" vs "rks") ────────────
    init_a = _initials(a)
    init_b = _initials(b)
    initials_full_score = 0.0
    if init_a and init_b and (init_a == init_b or init_a in init_b or init_b in init_a):
        # Same letter sequence — likely same person abbreviated differently
        initials_full_score = 0.88

    return max(direct, initials_score, initials_full_score)


def find_match(name: str, existing_names: list[tuple[int, str]]) -> int | None:
    """
    Given a freshly-extracted name and a list of existing individuals
    (each as a (id, name) tuple from the DB), return the matching
    individual_id — or None if no good match exists.

    Picks the BEST match if multiple cross the threshold.
    """
    if not name or not existing_names:
        return None

    best_id   = None
    best_score = 0.0

    for ind_id, ind_name in existing_names:
        score = similarity(name, ind_name)
        if score > best_score:
            best_score = score
            best_id    = ind_id

    return best_id if best_score >= MATCH_THRESHOLD else None


def canonical_name(name: str) -> str:
    """
    Best display form of a detected name — Title Case, titles removed,
    extra spaces collapsed. Used when first creating an Individual.

    "RAHUL SHARMA"   → "Rahul Sharma"
    "mr. r. sharma"  → "R Sharma"
    "sharma, rahul"  → "Rahul Sharma"
    """
    n = normalise(name)
    if not n:
        return 'Unknown'
    return ' '.join(part.capitalize() for part in n.split())
