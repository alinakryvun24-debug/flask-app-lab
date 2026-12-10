from flask_wtf import FlaskForm
from sqlalchemy import func
from wtforms import BooleanField, EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp, ValidationError

from app import db
from .models import User


def strip_text(value):
    return value.strip() if value else value


def validate_password_bytes(form, field):
    if len(field.data.encode('utf-8')) > 72:
        raise ValidationError('Пароль має містити не більше 72 байтів.')


class RegistrationForm(FlaskForm):
    username = StringField(
        'Ім’я користувача',
        filters=[strip_text],
        validators=[
            DataRequired(message='Введіть ім’я користувача.'),
            Length(min=4, max=16, message='Ім’я має містити від 4 до 16 символів.'),
            Regexp(
                r'^[A-Za-z][A-Za-z0-9_.]*$',
                message='Почніть з латинської літери. Далі можна використовувати латинські літери, цифри, крапки та підкреслення.'
            )
        ],
        render_kw={'autocomplete': 'username'}
    )
    email = EmailField(
        'Електронна пошта',
        filters=[strip_text],
        validators=[
            DataRequired(message='Введіть електронну пошту.'),
            Length(max=254, message='Адреса занадто довга.'),
            Email(message='Введіть коректну адресу електронної пошти.')
        ],
        render_kw={'autocomplete': 'email'}
    )
    password = PasswordField(
        'Пароль',
        validators=[
            DataRequired(message='Введіть пароль.'),
            Length(min=6, message='Пароль має містити щонайменше 6 символів.'),
            validate_password_bytes
        ],
        render_kw={'autocomplete': 'new-password'}
    )
    confirm_password = PasswordField(
        'Підтвердіть пароль',
        validators=[
            DataRequired(message='Підтвердіть пароль.'),
            EqualTo('password', message='Паролі не збігаються.'),
            validate_password_bytes
        ],
        render_kw={'autocomplete': 'new-password'}
    )
    submit = SubmitField('Зареєструватися')

    def validate_username(self, field):
        statement = db.select(User.id).where(User.username == field.data)
        if db.session.scalar(statement) is not None:
            raise ValidationError('Це ім’я користувача вже зайняте.')

    def validate_email(self, field):
        statement = db.select(User.id).where(func.lower(User.email) == field.data.lower())
        if db.session.scalar(statement) is not None:
            raise ValidationError('Цю електронну пошту вже зареєстровано.')


class LoginForm(FlaskForm):
    identifier = StringField(
        'Ім’я користувача або email',
        filters=[strip_text],
        validators=[DataRequired(message='Введіть ім’я користувача або email.'), Length(max=254)],
        render_kw={'autocomplete': 'username'}
    )
    password = PasswordField(
        'Пароль',
        validators=[DataRequired(message='Введіть пароль.'), validate_password_bytes],
        render_kw={'autocomplete': 'current-password'}
    )
    remember = BooleanField('Запам’ятати мене')
    submit = SubmitField('Увійти')
