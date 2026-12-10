from datetime import UTC, datetime

from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    TextAreaField,
    BooleanField,
    DateTimeLocalField,
    SelectField,
    SelectMultipleField,
    SubmitField
)
from wtforms.validators import DataRequired, InputRequired, Length

from app import db
from app.users.models import User
from .models import Tag


class PostForm(FlaskForm):
    title = StringField(
        'Заголовок',
        validators=[
            DataRequired(message='Введіть заголовок.'),
            Length(max=150, message='Максимум 150 символів.')
        ]
    )

    content = TextAreaField(
        'Текст поста',
        validators=[
            DataRequired(message='Введіть текст поста.')
        ]
    )

    enabled = BooleanField(
        'Активний пост',
        default=True
    )

    publish_date = DateTimeLocalField(
        'Дата та час публікації (UTC)',
        format='%Y-%m-%dT%H:%M',
        default=lambda: datetime.now(UTC).replace(tzinfo=None),
        validators=[
            DataRequired(message='Вкажіть дату та час.')
        ]
    )

    category = SelectField(
        'Категорія',
        choices=[
            ('news', 'Новини'),
            ('publication', 'Публікація'),
            ('tech', 'Технології'),
            ('other', 'Інше')
        ],
        default='other',
        validators=[DataRequired()]
    )

    author_id = SelectField(
        'Автор',
        coerce=int,
        validators=[InputRequired(message='Оберіть автора.')]
    )

    tags = SelectMultipleField(
        'Теги',
        coerce=int,
        render_kw={'size': 4, 'aria-describedby': 'tags-help'}
    )

    submit = SubmitField('Зберегти')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        authors = db.session.scalars(db.select(User).order_by(User.id))
        self.author_id.choices = [(author.id, author.username) for author in authors]

        tags = db.session.scalars(db.select(Tag).order_by(Tag.id))
        self.tags.choices = [(tag.id, tag.name) for tag in tags]

    def selected_tags(self):
        if not self.tags.data:
            return []

        statement = db.select(Tag).where(Tag.id.in_(self.tags.data))
        return db.session.scalars(statement).all()


class DeletePostForm(FlaskForm):
    submit = SubmitField('Видалити')
