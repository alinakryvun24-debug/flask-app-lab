import unittest

from app import create_app, db
from app.posts.models import Post, Tag
from app.users.models import User


class PostTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.client = self.app.test_client()

        self.context = self.app.app_context()
        self.context.push()

        db.create_all()

        user1 = User(username='user1', email='user1@example.invalid', password='!')
        user2 = User(username='user2', email='user2@example.invalid', password='!')
        tags = [Tag(name='Flask'), Tag(name='Python')]
        db.session.add_all([user1, user2, *tags])
        post = Post(
            title='Тестовий пост',
            content='Текст тестового поста.',
            category='tech',
            user=user1,
            tags=[tags[0]]
        )

        db.session.add(post)
        db.session.commit()
        self.post_id = post.id
        self.author_id = user2.id
        self.tag_ids = [tag.id for tag in tags]

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    # Створення поста
    def test_create_post(self):
        response = self.client.post('/post/create', data={
            'title': 'Новий пост',
            'content': 'Новий текст.',
            'enabled': 'y',
            'publish_date': '2026-11-15T12:30',
            'category': 'news',
            'author_id': str(self.author_id),
            'tags': [str(tag_id) for tag_id in self.tag_ids]
        })

        self.assertEqual(response.status_code, 302)

        post = db.session.scalar(
            db.select(Post).where(Post.title == 'Новий пост')
        )

        self.assertIsNotNone(post)
        self.assertEqual(post.content, 'Новий текст.')
        self.assertEqual(post.user.username, 'user2')
        self.assertEqual([tag.name for tag in post.tags], ['Flask', 'Python'])
        self.assertIn(post, post.tags[0].posts)
        self.assertIn(post, post.user.posts)

    def test_unknown_author_is_rejected(self):
        response = self.client.post('/post/create', data={
            'title': 'Новий пост',
            'content': 'Новий текст.',
            'publish_date': '2026-11-15T12:30',
            'category': 'news',
            'author_id': '999'
        })

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(db.session.scalar(
            db.select(Post).where(Post.title == 'Новий пост')
        ))

    # Перегляд списку
    def test_posts_list(self):
        response = self.client.get('/post')

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'Тестовий пост',
            response.get_data(as_text=True)
        )

    # Перегляд одного поста
    def test_post_detail(self):
        response = self.client.get(f'/post/{self.post_id}')

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'Текст тестового поста.',
            response.get_data(as_text=True)
        )
        self.assertIn('user1', response.get_data(as_text=True))
        self.assertIn('Flask', response.get_data(as_text=True))

    # Редагування поста
    def test_update_post(self):
        response = self.client.post(
            f'/post/{self.post_id}/update',
            data={
                'title': 'Оновлений пост',
                'content': 'Оновлений текст.',
                'enabled': 'y',
                'publish_date': '2026-11-15T13:00',
                'category': 'other',
                'author_id': str(self.author_id)
            }
        )

        self.assertEqual(response.status_code, 302)

        db.session.expire_all()
        post = db.session.get(Post, self.post_id)

        self.assertEqual(post.title, 'Оновлений пост')
        self.assertEqual(post.content, 'Оновлений текст.')
        self.assertEqual(post.category, 'other')
        self.assertEqual(post.user_id, self.author_id)
        self.assertEqual(post.tags, [])

    # Видалення поста
    def test_delete_post(self):
        response = self.client.post(
            f'/post/{self.post_id}/delete'
        )

        self.assertEqual(response.status_code, 302)
        self.assertIsNone(
            db.session.get(Post, self.post_id)
        )

    # Неіснуючий пост
    def test_missing_post(self):
        response = self.client.get('/post/999')

        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
