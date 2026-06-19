# FinTrack — AI-Powered Personal Finance Tracker

A Flask-based personal finance tracker that imports transactions directly from PDF bank statements. Uploads are parsed, categorised, and grouped by the account holder the AI detects on each statement — so a family can upload statements from multiple people and view consolidated or individual analytics.

Built as a college mini-project. Intentionally simple architecture, single-file SQLite database, no Docker, no microservices.

---

## ✨ Features

- **PDF bank-statement upload** — drag-and-drop or file-picker, multi-file supported.
- **AI individual identification** — the account holder name is extracted from each PDF and fuzzy-matched against existing individuals. *"Rahul Sharma"* and *"R. Sharma"* are recognised as the same person via difflib-based similarity (no LLM call needed for this — runs in microseconds).
- **Automatic categorisation** — rule-based first (Swiggy → Food, BPCL → Fuel, Amazon → Shopping, etc.), with optional Hugging Face Mistral-7B API fallback for unknown descriptions.
- **Consolidated Family View + per-individual dashboard** — single dropdown switches between "all family" and any detected person. KPIs, transaction lists, and document analytics all re-scope together.
- **Smart month selector** — defaults to the latest month with actual data, never the calendar's current month. Dropdown only lists months containing transactions.
- **Auth + multi-user** — every user has their own private set of individuals, documents, and transactions.

---

## 🧱 Tech Stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12, Flask 3.1 |
| ORM | Flask-SQLAlchemy 3.1, SQLAlchemy 2.0 |
| Database | SQLite (file: `database/finance.db`) |
| Auth | Flask-Login 0.6 + Flask-WTF 1.3 (CSRF protection) |
| PDF parsing | pdfplumber 0.11 (text extraction only — no OCR) |
| Identity matching | Python `difflib.SequenceMatcher` + custom name normalisation |
| Categorisation | Rule-based keywords + optional Hugging Face Inference API fallback |
| Frontend | Pure-Python HTML renderer (no Jinja templates), Bootstrap Icons via CDN |
| Configuration | python-dotenv |

---

## 📦 Project Structure

```
personal-finance-tracker/
├── app.py                       # Flask app factory + create_all() on first run
├── config.py                    # Loads .env, sets SQLAlchemy URI + secret key
├── extensions.py                # db, login_manager, csrf singletons
├── models.py                    # User, Individual, Category, Document, Transaction
├── forms.py                     # LoginForm, RegisterForm, UploadForm
├── renderer.py                  # Pure-Python HTML rendering for every page
├── theme.py                     # CSS design system as a Python string
├── seed_demo.py                 # Optional: seed 6 months of demo transactions
├── diagnose.py                  # Optional: dump DB state + re-parse PDFs to terminal
├── requirements.txt
├── .env                         # SECRET_KEY, FLASK_DEBUG, HF_API_KEY (gitignored)
├── database/finance.db          # SQLite DB (gitignored)
├── routes/
│   ├── auth.py                  # /auth/login, /auth/register, /auth/logout
│   ├── main.py                  # /dashboard + /api/chart-data
│   ├── transactions.py          # /transactions/ (read-only list)
│   └── upload.py                # /upload/ (POST processing pipeline)
├── services/
│   ├── financial_parser.py      # Regex-based date/amount/Dr-Cr extraction
│   ├── categorizer.py           # Rule keywords + HF API fallback
│   ├── identity_matcher.py      # Fuzzy name matching (difflib)
│   ├── document_classifier.py   # Classifies bank statement vs other
│   ├── hugging_face.py          # Mistral-7B HTTP wrapper
│   └── florence_ai.py           # Florence-2 vision OCR (parked — not in live flow)
└── uploads/                     # User-uploaded PDFs (gitignored)
```

---

## 🗄️ Database Schema

```
users           ──┬──< individuals    (one user owns many individuals)
                  ├──< documents      (one user owns many documents)
                  └──< transactions   (one user owns many transactions)

individuals     ──┬──< documents      (each statement belongs to a person)
                  └──< transactions   (each transaction belongs to a person)

documents       ────< transactions    (each transaction comes from one PDF)

categories      ────< transactions    (each transaction has zero or one category)
```

Manual transaction entry was intentionally removed in this version — every transaction must come from an uploaded document and be linked to an identified person.

---

## 🚀 Setup

### 1. Clone

```bash
git clone https://github.com/shivangmaini/personal-finance-tracker.git
cd personal-finance-tracker
```

### 2. Virtual environment

```bash
python3.12 -m venv venv
source venv/bin/activate    # macOS / Linux
# venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

### 3. Environment file

Create a `.env` file in the project root:

```env
SECRET_KEY=replace_with_a_random_64_char_hex_string
FLASK_ENV=development
FLASK_DEBUG=1

# Optional — used only for fallback categorisation of unknown
# transaction descriptions. Leave empty to use rule-based only.
HF_API_KEY=
```

Generate a secret key with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 4. Run

```bash
python app.py
```

Flask creates `database/finance.db` and seeds 15 default categories on first launch. Open `http://127.0.0.1:5000` in your browser.

---

## 💡 Using the App

1. **Register** an account at `/auth/register`.
2. **(Optional)** Seed 6 months of demo data:
   ```bash
   python seed_demo.py your@email.com
   ```
3. **Upload** a PDF bank statement at `/upload/`. The app will:
   - Extract the text via pdfplumber
   - Detect the account holder name
   - Fuzzy-match against existing individuals (or create a new one)
   - Parse every transaction line, categorise it, link it to the detected person
4. **Dashboard** at `/dashboard` — the dropdown at the top switches between "Consolidated Family View" and each detected individual. KPIs, transaction list, and document breakdowns all re-scope together.

---

## 🧠 Design Decisions

A few things I deliberately chose to *not* do, with reasons:

- **No image OCR / Florence-2 in the live pipeline.** Florence-2 is a 460M-parameter vision model that takes 1–5 minutes to run on a typical laptop CPU. PDFs from any major Indian bank export with a real text layer, so pdfplumber handles them in milliseconds. `services/florence_ai.py` is import-safe and parked for a future scanned-statement feature.
- **No Postgres / Docker / microservices.** SQLite is more than enough for a single-user finance app and keeps deployment to *"clone, install requirements, run python app.py."* This is intentional, not a limitation.
- **No Jinja templates.** All HTML is rendered by `renderer.py` as Python f-string-like concatenation. This was a deliberate choice during development to keep the project flat and easy to navigate for a beginner — every page's HTML lives in one file, not split between Python and template directories.
- **Manual transaction entry removed.** Earlier versions had an "Add Transaction" form. It was removed when the AI-import flow became the canonical source, because mixing manual and parsed transactions made the per-document analytics confusing.
- **HF API is optional.** The rule-based categorizer handles ~80% of typical Indian merchant names (Swiggy, BPCL, BigBasket, etc.) without any network call. The HF API only fires when a description doesn't match any rule, and it gracefully falls back to "Other" if no API key is configured.

---

## ⚠️ Known Limitations

- **Text-based PDFs only.** Scanned bank statements (images) are rejected with a clear error message — the user is asked to download a text-based PDF export from their bank's website instead.
- **English statements only.** The regex date/amount patterns assume Indian-format dates (`DD/MM/YYYY`) and comma-grouped rupee amounts.
- **No password reset flow.** The auth blueprint covers register/login/logout only.
- **No `migrate` history.** Schema changes require `rm database/finance.db && python app.py` to rebuild. Flask-Migrate is installed but not wired up — fine for a mini-project, not for production.

---

## 🧪 Diagnostic Tool

If something on the dashboard looks wrong, run:

```bash
python diagnose.py your@email.com
```

This dumps the actual database state for your user — number of individuals, documents, transactions, the month-by-month distribution of transactions, expense breakdown by category, and a re-parse of `uploads/Mother_Bank_Statement.pdf` showing exactly what the parser sees and how it categorises each line.

---

## 📄 License

This is a college mini-project. Use, fork, and learn from it freely.

---

## 🙏 Acknowledgements

### Mentors & Sponsors

- **CDAC Institute** and **SM Vita** — for teaching me the *Python for Web Programming* course, covering Python fundamentals, Flask, and SQL. The architectural patterns used throughout this project (app factory, blueprints, SQLAlchemy ORM, session-based auth) were learned there.
- **Vidyalankar Institute** — for sponsoring my course fee and making the entire learning opportunity possible.

### Open Source

- **pdfplumber** for reliable PDF text extraction
- **Hugging Face Inference API** for optional Mistral-7B categorisation fallback
- **Bootstrap Icons** for the icon set
- **Flask** and the broader Python ecosystem
