"""
config.py — Application Configuration
--------------------------------------
Concept: Flask apps read settings from a config object. We keep ALL
sensitive values (secret keys, DB paths) in a .env file and read them
with os.environ.get(). Never hardcode secrets directly in code.

The two-argument form  os.environ.get('KEY', 'fallback')  means:
  "Read KEY from the environment, or use 'fallback' if it isn't set."
"""
import os
from dotenv import load_dotenv

load_dotenv()  # Load .env into os.environ before we read it

# Absolute path to the project root directory.
# os.path.abspath(__file__) → full path of this file
# os.path.dirname(...)      → strip the filename, keep only the directory
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # ── Security ──────────────────────────────────────────────────────────
    # Used by Flask to sign cookies and CSRF tokens.
    # MUST be a long random string in production.
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-only-change-this-in-production')

    # ── Database ──────────────────────────────────────────────────────────
    # We build an absolute path so SQLite always finds the file regardless
    # of where you run `python app.py` from.
    #
    # sqlite:///   means "relative path from the root of your project"
    # sqlite:////  (four slashes) means absolute path
    #
    # os.path.join builds:  /Users/you/Projects/fintrack/database/finance.db
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'sqlite:///' + os.path.join(BASE_DIR, 'database', 'finance.db')
    )

    # Disable a Flask-SQLAlchemy feature that sends a signal on every
    # model change — we don't need it and it wastes memory.
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ── Flask-WTF CSRF protection ──────────────────────────────────────────
    # CSRF (Cross-Site Request Forgery) protection is ON by default.
    # Every HTML form must include {{ form.hidden_tag() }} to pass the check.
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600   # Token expires after 1 hour (seconds)
