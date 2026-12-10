from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db

if TYPE_CHECKING:
    from app.users.models import User


post_tags = db.Table(
    'post_tags',
    db.Column('post_id', db.ForeignKey('posts.id'), primary_key=True),
    db.Column('tag_id', db.ForeignKey('tags.id'), primary_key=True)
)


class Post(db.Model):
    __tablename__ = 'posts'

    id: Mapped[int] = mapped_column(primary_key=True)

    title: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    posted: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC).replace(tzinfo=None),
        nullable=False
    )

    category: Mapped[str] = mapped_column(
        Enum(
            'news',
            'publication',
            'tech',
            'other',
            name='post_category'
        ),
        default='other',
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey('users.id', name='fk_posts_user_id_users'),
        index=True
    )
    user: Mapped['User'] = relationship(back_populates='posts')

    tags: Mapped[list['Tag']] = relationship(
        secondary=post_tags,
        back_populates='posts',
        order_by='Tag.id'
    )

    def __repr__(self):
        return f'<Post {self.id}: {self.title}>'


class Tag(db.Model):
    __tablename__ = 'tags'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)

    posts: Mapped[list['Post']] = relationship(
        secondary=post_tags,
        back_populates='tags',
        order_by='Post.id'
    )
