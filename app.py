"""
app.py — Flask Application Factory (Pure Python UI)
---------------------------------------------------
NO HTML templates, NO CSS files, NO JS files.
All UI is rendered inline by renderer.py.
Extensions live in extensions.py — app.py only wires them
together with the Flask app via init_app().
"""
from flask import Flask
from dotenv import load_dotenv
from extensions import db, login_manager, migrate, csrf


def create_app():
    """Create, configure, and return the Flask application."""
    load_dotenv()

    app = Flask(__name__)
    app.config.from_object('config.Config')

    # Upload config
    app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50 MB max upload

    # ── Bind extensions to this app instance
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please sign in to continue.'
    login_manager.login_message_category = 'warning'

    # ── Register blueprints
    from routes.auth import auth
    from routes.main import main
    from routes.transactions import transactions
    from routes.upload import upload

    app.register_blueprint(auth)
    app.register_blueprint(main)
    app.register_blueprint(transactions)
    app.register_blueprint(upload)

    # ── Initialise database
    with app.app_context():
        import models  # noqa: F401
        db.create_all()
        _seed_categories()

    return app


def _seed_categories():
    """Insert 15 default categories on first boot."""
    from models import Category
    if Category.query.count() > 0:
        return

    defaults = [
        Category(name='Salary',         type='income',  icon='bi-briefcase'),
        Category(name='Freelance',      type='income',  icon='bi-laptop'),
        Category(name='Investment',     type='income',  icon='bi-graph-up'),
        Category(name='Business',       type='income',  icon='bi-building'),
        Category(name='Gift',           type='income',  icon='bi-gift'),
        Category(name='Food & Dining',  type='expense', icon='bi-cup-hot'),
        Category(name='Transportation', type='expense', icon='bi-car-front'),
        Category(name='Shopping',       type='expense', icon='bi-bag'),
        Category(name='Entertainment',  type='expense', icon='bi-film'),
        Category(name='Healthcare',     type='expense', icon='bi-heart-pulse'),
        Category(name='Education',      type='expense', icon='bi-book'),
        Category(name='Utilities',      type='expense', icon='bi-lightning'),
        Category(name='Rent',           type='expense', icon='bi-house'),
        Category(name='Travel',         type='expense', icon='bi-airplane'),
        Category(name='Other',          type='expense', icon='bi-three-dots'),
    ]
    db.session.add_all(defaults)
    db.session.commit()


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
