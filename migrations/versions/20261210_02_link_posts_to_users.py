"""Link posts to authors and migrate existing author names

Revision ID: 20261210_02
Revises: 20261210_01
"""
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


revision = '20261210_02'
down_revision = '20261210_01'
branch_labels = None
depends_on = None


posts = sa.table(
    'posts',
    sa.column('author', sa.String(20)),
    sa.column('user_id', sa.Integer())
)
users = sa.table(
    'users',
    sa.column('id', sa.Integer()),
    sa.column('username', sa.String(20)),
    sa.column('email', sa.String(254)),
    sa.column('password', sa.String(255))
)


def upgrade():
    op.rename_table('post', 'posts')
    op.add_column('posts', sa.Column('user_id', sa.Integer(), nullable=True))

    connection = op.get_bind()
    legacy_names = connection.scalars(sa.select(posts.c.author).distinct()).all()
    for username in legacy_names:
        existing_user_id = connection.scalar(
            sa.select(users.c.id).where(users.c.username == username)
        )
        if existing_user_id is None:
            # Keep the author name. Migrated records cannot be used to sign in.
            connection.execute(users.insert().values(
                username=username,
                email=f'legacy-{uuid4().hex}@example.invalid',
                password='!'
            ))

    author_id = sa.select(users.c.id).where(
        users.c.username == posts.c.author
    ).scalar_subquery()
    connection.execute(posts.update().values(user_id=author_id))

    with op.batch_alter_table('posts') as batch_op:
        batch_op.alter_column('user_id', existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key(
            'fk_posts_user_id_users', 'users', ['user_id'], ['id']
        )
        batch_op.create_index('ix_posts_user_id', ['user_id'])
        batch_op.drop_column('author')


def downgrade():
    op.add_column('posts', sa.Column('author', sa.String(20), nullable=True))
    username = sa.select(users.c.username).where(
        users.c.id == posts.c.user_id
    ).scalar_subquery()
    op.get_bind().execute(posts.update().values(author=username))

    with op.batch_alter_table('posts') as batch_op:
        batch_op.alter_column('author', existing_type=sa.String(20), nullable=False)
        batch_op.drop_index('ix_posts_user_id')
        batch_op.drop_constraint('fk_posts_user_id_users', type_='foreignkey')
        batch_op.drop_column('user_id')

    op.rename_table('posts', 'post')
