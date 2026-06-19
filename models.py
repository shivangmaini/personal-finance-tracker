"""
models.py — Database Models
-----------------------------
Tables:
  users          one  ──→  many  documents       (every doc belongs to a logged-in user)
  individuals    one  ──→  many  documents       (every doc belongs to a detected person)
  individuals    one  ──→  many  transactions
  documents      one  ──→  many  transactions
  categories     one  ──→  many  transactions    (optional)

NEW in Phase 7:
  Individual — a real person detected from one or more bank statements.
                user_id keeps it scoped to the logged-in account so
                two users on the same machine can't see each other's
                individuals.

  Transaction.individual_id and Document.individual_id — both required
                so every imported transaction is traceable to a person.
"""
from datetime import datetime, date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ══════════════════════════════════════════════════════════
# USER  (auth account — owns Individuals, Documents, Transactions)
# ══════════════════════════════════════════════════════════
class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id            = db.Column(db.Integer,     primary_key=True)
    username      = db.Column(db.String(80),  unique=True, nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at    = db.Column(db.DateTime,    default=datetime.utcnow)

    individuals  = db.relationship('Individual',  backref='user', lazy=True, cascade='all, delete-orphan')
    documents    = db.relationship('Document',    backref='user', lazy=True, cascade='all, delete-orphan')
    transactions = db.relationship('Transaction', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


# ══════════════════════════════════════════════════════════
# INDIVIDUAL  (a real person — e.g. "Rahul Sharma" — detected by AI)
# ══════════════════════════════════════════════════════════
class Individual(db.Model):
    """
    One row per real person whose bank statements have been uploaded.

    Created lazily during upload:
      • If routes/upload.py extracts an account_holder that fuzzy-matches
        an existing Individual.name, the new Document is linked there.
      • Otherwise a new Individual row is created.

    Scoped to user_id so each logged-in user has their own family graph.
    """
    __tablename__ = 'individuals'

    id           = db.Column(db.Integer,     primary_key=True)
    name         = db.Column(db.String(120), nullable=False)
    created_at   = db.Column(db.DateTime,    default=datetime.utcnow)

    user_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Reverse navigations
    documents    = db.relationship('Document',    backref='individual', lazy=True)
    transactions = db.relationship('Transaction', backref='individual', lazy=True)

    def __repr__(self):
        return f'<Individual {self.name} (#{self.id})>'


# ══════════════════════════════════════════════════════════
# CATEGORY  (pre-seeded buckets — Salary, Food & Dining, etc.)
# ══════════════════════════════════════════════════════════
class Category(db.Model):
    __tablename__ = 'categories'

    id   = db.Column(db.Integer,    primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    type = db.Column(db.String(10), nullable=False)        # 'income' or 'expense'
    icon = db.Column(db.String(50), default='bi-tag')

    transactions = db.relationship('Transaction', backref='category', lazy=True)

    def __repr__(self):
        return f'<Category {self.name}>'


# ══════════════════════════════════════════════════════════
# DOCUMENT  (uploaded bank-statement PDF)
# ══════════════════════════════════════════════════════════
class Document(db.Model):
    __tablename__ = 'documents'

    id               = db.Column(db.Integer,     primary_key=True)
    filename         = db.Column(db.String(255), nullable=False)   # uuid-on-disk
    original_name    = db.Column(db.String(255), nullable=False)   # what the user uploaded
    file_path        = db.Column(db.String(500), nullable=True)
    document_type    = db.Column(db.String(50),  nullable=True)    # 'bank_statement', 'other', …
    account_holder   = db.Column(db.String(100), nullable=True)    # raw text extracted by AI
    bank_name        = db.Column(db.String(100), nullable=True)
    total_imported   = db.Column(db.Integer,     default=0)
    processing_status= db.Column(db.String(20),  default='pending')
    uploaded_at      = db.Column(db.DateTime,    default=datetime.utcnow)

    user_id          = db.Column(db.Integer, db.ForeignKey('users.id'),       nullable=False)
    individual_id    = db.Column(db.Integer, db.ForeignKey('individuals.id'), nullable=True)
    # ↑ nullable=True because the FK is set AFTER parsing — pending/failed docs
    #   may have no individual yet. Successful imports always set it.

    transactions = db.relationship('Transaction', backref='document', lazy=True)

    def __repr__(self):
        return f'<Document {self.original_name} [{self.processing_status}]>'


# ══════════════════════════════════════════════════════════
# TRANSACTION  (one line item parsed from a document)
# ══════════════════════════════════════════════════════════
class Transaction(db.Model):
    __tablename__ = 'transactions'

    id          = db.Column(db.Integer,     primary_key=True)
    title       = db.Column(db.String(100), nullable=False)
    amount      = db.Column(db.Float,       nullable=False)
    type        = db.Column(db.String(10),  nullable=False)        # 'income' / 'expense'
    date        = db.Column(db.Date,        nullable=False, default=date.today)
    notes       = db.Column(db.Text,        nullable=True)
    created_at  = db.Column(db.DateTime,    default=datetime.utcnow)

    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'),       nullable=False)
    category_id   = db.Column(db.Integer, db.ForeignKey('categories.id'),  nullable=True)
    document_id   = db.Column(db.Integer, db.ForeignKey('documents.id'),   nullable=False)
    individual_id = db.Column(db.Integer, db.ForeignKey('individuals.id'), nullable=False)
    # ↑ Both now nullable=False — Phase 7 removed manual transactions, so
    #   EVERY transaction must come from a document AND belong to a person.

    def __repr__(self):
        return f'<Transaction {self.title}: ₹{self.amount:.2f}>'
