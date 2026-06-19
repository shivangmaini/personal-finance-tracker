"""
routes/auth.py — Authentication Blueprint
------------------------------------------
Uses renderer.py for all HTML generation — no Jinja templates.
"""
from flask import Blueprint, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import User
from forms import LoginForm, RegisterForm
from renderer import page_login, page_register

auth = Blueprint('auth', __name__, url_prefix='/auth')


@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    form = LoginForm()

    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(next_page or url_for('main.dashboard'))

        flash('Invalid email or password. Please try again.', 'danger')

    return page_login(csrf_token=form.csrf_token.current_token if hasattr(form, 'csrf_token') else '')


@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    form = RegisterForm()

    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        username = form.username.data.strip()

        if User.query.filter_by(email=email).first():
            flash('That email is already registered. Please sign in.', 'warning')
            return redirect(url_for('auth.login'))

        if User.query.filter_by(username=username).first():
            flash('That username is already taken. Please choose another.', 'warning')
            return page_register(csrf_token=form.csrf_token.current_token if hasattr(form, 'csrf_token') else '')

        new_user = User(username=username, email=email)
        new_user.set_password(form.password.data)
        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)
        flash(f'Account created! Welcome to FinTrack, {new_user.username}!', 'success')
        return redirect(url_for('main.dashboard'))

    return page_register(csrf_token=form.csrf_token.current_token if hasattr(form, 'csrf_token') else '')


@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been signed out. See you soon!', 'info')
    return redirect(url_for('auth.login'))
