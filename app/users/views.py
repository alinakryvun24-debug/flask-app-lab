from flask import (
    current_app, flash, make_response, redirect,
    render_template, request, session, url_for
)
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app import db
from . import users_bp
from .forms import LoginForm, RegistrationForm
from .models import User


@users_bp.route('/hi/<string:name>')
def greetings(name):
    name = name.upper()
    age = request.args.get("age", None, type=int)
    return render_template("users/hi.html", name=name, age=age)


@users_bp.route('/admin')
def admin():
    to_url = url_for(
        "users.greetings",
        name="administrator",
        age=45,
        _external=True
    )
    return redirect(to_url)


@users_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('users.account'))

    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data.lower())
        user.set_password(form.password.data)
        db.session.add(user)

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash('Це ім’я користувача або email уже зайняті.', 'danger')
        else:
            flash('Реєстрація успішна! Тепер можна увійти.', 'success')
            return redirect(url_for('users.login'))

    return render_template('register.html', title='Реєстрація', form=form)


@users_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('users.account'))

    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.identifier.data
        if '@' in identifier:
            statement = db.select(User).where(func.lower(User.email) == identifier.lower())
        else:
            statement = db.select(User).where(User.username == identifier)

        user = db.session.scalar(statement)
        if user is not None and user.check_password(form.password.data):
            if user.password.startswith(('scrypt:', 'pbkdf2:')):
                user.set_password(form.password.data)
                db.session.commit()

            session.clear()
            login_user(user, remember=form.remember.data)
            flash('Ви успішно увійшли в систему!', 'success')
            return redirect(url_for('users.account'))

        flash('Неправильне ім’я користувача, email або пароль.', 'danger')

    return render_template('login.html', title='Вхід', form=form)


@users_bp.get('/account')
@login_required
def account():
    return render_template('account.html', title='Профіль', user=current_user)


@users_bp.get('/')
@login_required
def all_users():
    users = db.session.scalars(db.select(User).order_by(User.id)).all()
    return render_template('users_list.html', title='Користувачі', users=users)


def auth_cookie_names():
    return {
        current_app.config['SESSION_COOKIE_NAME'],
        current_app.config.get('REMEMBER_COOKIE_NAME', 'remember_token')
    }


@users_bp.get('/profile')
@login_required
def profile():
    cookies = [
        (key, value)
        for key, value in request.cookies.items()
        if key not in auth_cookie_names()
    ]

    return render_template(
        'profile.html',
        title='Налаштування cookies',
        username=current_user.username,
        cookies=cookies,
        theme=request.cookies.get('profile_theme', 'light')
    )


# Додавання cookie
@users_bp.route('/cookies/add', methods=['POST'])
@login_required
def add_cookie():
    key = request.form.get('key', '').strip()
    value = request.form.get('value', '')
    max_age = request.form.get('max_age', type=int)

    if not key or max_age is None or max_age <= 0:
        flash('Введіть ключ і правильний термін дії cookie!', 'error')
        return redirect(url_for('users.profile'))

    if key in auth_cookie_names():
        flash('Цей ключ зарезервований для входу в систему.', 'error')
        return redirect(url_for('users.profile'))

    response = make_response(redirect(url_for('users.profile')))
    response.set_cookie(key, value, max_age=max_age)
    flash('Cookie успішно додано!', 'success')
    return response


# Видалення однієї cookie
@users_bp.route('/cookies/delete', methods=['POST'])
@login_required
def delete_cookie():
    key = request.form.get('key', '').strip()

    if not key:
        flash('Введіть ключ cookie для видалення!', 'error')
        return redirect(url_for('users.profile'))

    if key in auth_cookie_names():
        flash('Цей ключ зарезервований для входу в систему.', 'error')
        return redirect(url_for('users.profile'))

    response = make_response(redirect(url_for('users.profile')))
    response.delete_cookie(key)
    flash('Cookie успішно видалено!', 'success')
    return response


# Видалення всіх cookies, крім службової cookie сесії Flask
@users_bp.route('/cookies/delete-all', methods=['POST'])
@login_required
def delete_all_cookies():
    response = make_response(redirect(url_for('users.profile')))
    for key in request.cookies:
        if key not in auth_cookie_names():
            response.delete_cookie(key)

    flash('Усі користувацькі cookies успішно видалено!', 'success')
    return response


# Зміна кольорової схеми профілю
@users_bp.route('/profile/theme', methods=['POST'])
@login_required
def change_theme():
    theme = request.form.get('theme')

    if theme not in ['light', 'dark']:
        flash('Невідома кольорова схема!', 'error')
        return redirect(url_for('users.profile'))

    response = make_response(redirect(url_for('users.profile')))
    response.set_cookie('profile_theme', theme, max_age=31536000)

    return response


# Вихід із системи
@users_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    session.pop('csrf_token', None)
    flash('Ви вийшли із системи.', 'info')
    return redirect(url_for('users.login'))
