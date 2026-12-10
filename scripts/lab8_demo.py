"""Створення тестових даних через Flask Shell у порожній базі."""

from werkzeug.security import generate_password_hash

from app import db
from app.posts.models import Post, Tag
from app.users.models import User


def seed_demo():
    for model in (User, Tag, Post):
        if db.session.scalar(db.select(model.id).limit(1)) is not None:
            raise RuntimeError('Для демонстрації потрібна порожня база з виконаними міграціями.')

    user1 = User(
        username='user1',
        email='user1@example.invalid',
        password=generate_password_hash('lab8-demo-user1')
    )
    user2 = User(
        username='user2',
        email='user2@example.invalid',
        password=generate_password_hash('lab8-demo-user2')
    )
    flask = Tag(name='Flask')
    python = Tag(name='Python')
    sqlite = Tag(name='SQLite')

    rows = [
        ('Знайомство з Flask', 'Створення сторінок і маршрутів.', user1, [flask, python]),
        ('Шаблони Jinja', 'Спільний шаблон і блоки контенту.', user1, [flask]),
        ('Міграції SQLite', 'Зміни схеми за допомогою Alembic.', user2, [sqlite]),
        ('Зв’язки в ORM', 'Зовнішні ключі та асоціативна таблиця.', user2, [python, sqlite]),
        ('Порівняння SQL-запитів', 'Завантаження зв’язків у SQLAlchemy.', user2, [flask, sqlite])
    ]

    db.session.add_all([user1, user2, flask, python, sqlite])
    for title, content, author, tags in rows:
        post = Post(title=title, content=content, category='tech', user=author)
        for tag in tags:
            post.tags.append(tag)
        db.session.add(post)

    db.session.commit()
    print('Додано 5 дописів, 2 авторів і 3 теги.')


seed_demo()
