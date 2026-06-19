"""
forms.py — WTForms Form Definitions (Phase 7: manual transactions removed)
"""
from flask_wtf import FlaskForm
from flask_wtf.file import MultipleFileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length


# ════════════════════════════════════════════
# AUTH FORMS
# ════════════════════════════════════════════

class LoginForm(FlaskForm):
    email    = StringField('Email',    validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit   = SubmitField('Sign In')


class RegisterForm(FlaskForm):
    username = StringField(
        'Username',
        validators=[DataRequired(), Length(min=3, max=80)]
    )
    email = StringField(
        'Email',
        validators=[DataRequired(), Email()]
    )
    password = PasswordField(
        'Password',
        validators=[DataRequired(), Length(min=6)]
    )
    confirm_password = PasswordField(
        'Confirm Password',
        validators=[DataRequired(), EqualTo('password', message='Passwords must match.')]
    )
    submit = SubmitField('Create Account')


# ════════════════════════════════════════════
# UPLOAD FORM  (PDF bank statements only)
# ════════════════════════════════════════════

class UploadForm(FlaskForm):
    """
    Multi-file PDF upload form.
    PDF-only by design — image OCR is disconnected to keep the
    laptop responsive (see services/florence_ai.py docstring).
    """
    statements = MultipleFileField(
        'Bank Statement PDFs',
        validators=[
            FileAllowed(['pdf'], 'Only PDF files are supported.')
        ]
    )
    submit = SubmitField('Upload & Process Documents')
