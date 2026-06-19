"""
extensions.py — Flask Extension Instances
------------------------------------------
WHY this file exists:
  When you run `python app.py`, Python loads it under the name '__main__'.
  But when routes/auth.py does `from app import db`, Python sees no module
  called 'app' in sys.modules (only '__main__'), so it imports app.py
  a SECOND TIME as a separate module — creating a second db instance that
  never has init_app() called on it, causing:
    RuntimeError: The current Flask app is not registered with this
                  'SQLAlchemy' instance.

  The solution: create all extension objects in a neutral file
  (this one) that has no imports from the rest of the project.
  Both app.py and models.py import from extensions.py, so they
  always share the exact same db instance — no matter how many
  times Python loads app.py.

  Import order that now works cleanly:
    extensions.py   → creates db, login_manager (no project imports)
    models.py       → from extensions import db, login_manager
    app.py          → from extensions import db, login_manager, ...
                      calls db.init_app(app) once
    routes/*.py     → from extensions import db  (same instance ✓)
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect

db            = SQLAlchemy()
login_manager = LoginManager()
migrate       = Migrate()
csrf          = CSRFProtect()
