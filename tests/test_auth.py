import unittest
from urllib.parse import urlsplit

from werkzeug.security import generate_password_hash

from app import create_app, db
from app.users.models import User


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.drop_all()

    def register(self, **changes):
        data = {
            'username': 'student1',
            'email': 'student1@example.com',
            'password': 'Demo-pass-9',
            'confirm_password': 'Demo-pass-9'
        }
        data.update(changes)
        return self.client.post('/users/register', data=data)

    def test_register_and_login_pages(self):
        for path, title in (
            ('/users/register', 'Реєстрація'),
            ('/users/login', 'Вхід у систему')
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(title, response.get_data(as_text=True))

    def test_registration_saves_a_bcrypt_hash(self):
        response = self.register()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(urlsplit(response.location).path, '/users/login')

        with self.app.app_context():
            user = db.session.scalar(db.select(User))
            self.assertEqual(user.username, 'student1')
            self.assertEqual(user.email, 'student1@example.com')
            self.assertTrue(user.password.startswith('$2b$'))
            self.assertTrue(user.check_password('Demo-pass-9'))
            self.assertFalse(user.check_password('wrong-password'))

    def test_duplicate_username_and_email(self):
        self.register()
        response = self.register(email='Student1@EXAMPLE.COM')
        page = response.get_data(as_text=True)
        self.assertIn('Це ім’я користувача вже зайняте.', page)
        self.assertIn('Цю електронну пошту вже зареєстровано.', page)

        with self.app.app_context():
            self.assertEqual(len(db.session.scalars(db.select(User)).all()), 1)

    def test_invalid_registration(self):
        response = self.register(
            username='1!',
            email='incorrect',
            password='ї' * 37,
            confirm_password='different'
        )
        page = response.get_data(as_text=True)
        self.assertIn('Ім’я має містити від 4 до 16 символів.', page)
        self.assertIn('Введіть коректну адресу електронної пошти.', page)
        self.assertIn('Пароль має містити не більше 72 байтів.', page)
        self.assertIn('Паролі не збігаються.', page)

        with self.app.app_context():
            self.assertIsNone(db.session.scalar(db.select(User.id)))

    def test_guest_redirected_from_protected_pages(self):
        for path in ('/users/account', '/users/', '/users/profile'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(urlsplit(response.location).path, '/users/login')

    def test_login_and_logout_with_remember_me(self):
        self.register()
        response = self.client.post('/users/login', data={
            'identifier': 'Student1@Example.com',
            'password': 'Demo-pass-9',
            'remember': 'y'
        })
        self.assertEqual(urlsplit(response.location).path, '/users/account')
        self.assertIsNotNone(self.client.get_cookie('remember_token'))

        with self.client.session_transaction() as session:
            self.assertIsInstance(session['_user_id'], str)

        account = self.client.get('/users/account').get_data(as_text=True)
        self.assertIn('Вітаємо, student1!', account)
        self.assertIn('student1@example.com', account)
        self.assertNotIn('/users/register', account)

        users = self.client.get('/users/').get_data(as_text=True)
        self.assertIn('Користувачі (1)', users)
        self.assertIn('student1@example.com', users)
        self.assertEqual(
            urlsplit(self.client.get('/users/register').location).path,
            '/users/account'
        )

        self.client.delete_cookie(self.app.config['SESSION_COOKIE_NAME'])
        self.assertEqual(self.client.get('/users/account').status_code, 200)

        response = self.client.post('/users/logout')
        self.assertEqual(urlsplit(response.location).path, '/users/login')
        self.assertIsNone(self.client.get_cookie('remember_token'))
        self.assertEqual(self.client.get('/users/account').status_code, 302)

    def test_wrong_password_does_not_log_in(self):
        self.register()
        response = self.client.post('/users/login', data={
            'identifier': 'student1',
            'password': 'wrong-password'
        })
        self.assertIn(
            'Неправильне ім’я користувача, email або пароль.',
            response.get_data(as_text=True)
        )
        self.assertEqual(self.client.get('/users/account').status_code, 302)

    def test_legacy_author_can_sign_in(self):
        with self.app.app_context():
            user = User(
                username='user1', email='user1@example.invalid',
                password=generate_password_hash('old-demo-pass')
            )
            db.session.add(user)
            db.session.commit()

        response = self.client.post('/users/login', data={
            'identifier': 'user1', 'password': 'old-demo-pass'
        })
        self.assertEqual(urlsplit(response.location).path, '/users/account')

        with self.app.app_context():
            user = db.session.scalar(db.select(User))
            self.assertTrue(user.password.startswith('$2b$'))
