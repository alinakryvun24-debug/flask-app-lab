from typing import TYPE_CHECKING

from flask_login import UserMixin
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from werkzeug.security import check_password_hash

from app import bcrypt, db, login_manager

if TYPE_CHECKING:
    from app.posts.models import Post


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password: Mapped[str] = mapped_column(String(255))

    posts: Mapped[list['Post']] = relationship(
        back_populates='user',
        cascade='all, delete-orphan'
    )


    def set_password(self, password):
        self.password = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        try:
            if self.password.startswith(('$2a$', '$2b$', '$2y$')):
                return bcrypt.check_password_hash(self.password, password)

            # Підтримуємо хеші авторів, створених у лабораторній №8.
            if self.password.startswith(('scrypt:', 'pbkdf2:')):
                return check_password_hash(self.password, password)
        except ValueError:
            return False

        return False


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (ValueError, OverflowError):
        return None
