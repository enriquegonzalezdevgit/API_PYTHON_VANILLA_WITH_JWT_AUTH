import json
import os
import sys
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from application.user_service import UserService  # noqa: E402
from domain.errors import DuplicateEmailError  # noqa: E402
from domain.repository.user_repository import UserRepository  # noqa: E402
from domain.user import User  # noqa: E402
from routes.user_routes import create_handler  # noqa: E402
from utils.tokens import TokenService  # noqa: E402

ANA = {'username': 'Ana', 'edad': 30, 'sexo': 'F', 'pais': 'Perú', 'email': 'ana@example.com', 'password': 'clave-segura'}
LUIS = {**ANA, 'username': 'Luis', 'sexo': 'M', 'email': 'luis@example.com'}


class MemoryRepository(UserRepository):

    def __init__(self):
        self.users = {}

    def get_all(self):
        return list(self.users.values())

    def get_by_id(self, user_id):
        return self.users.get(user_id)

    def get_by_email(self, email):
        return next((user for user in self.users.values() if user.email == email), None)

    def create(self, data):
        if self.get_by_email(data['email']):
            raise DuplicateEmailError('El email ya está registrado')
        user = User(id=len(self.users) + 1, **data)
        self.users[user.id] = user
        return user

    def update(self, user_id, data):
        user = self.users.get(user_id)
        if user:
            for field, value in data.items():
                setattr(user, field, value)
        return user

    def delete(self, user_id):
        return self.users.pop(user_id, None) is not None


def create_repository():
    """Usa PostgreSQL si se define TEST_DATABASE_URL; si no, un repositorio en memoria."""
    url = os.getenv('TEST_DATABASE_URL')
    if not url:
        return MemoryRepository()
    from infraestructure.database import Database
    from infraestructure.repository.user_repositoryImpl import UserRepositoryImpl
    database = Database(url)
    database.create_schema()
    with database.cursor() as cursor:
        cursor.execute('TRUNCATE users RESTART IDENTITY')
    return UserRepositoryImpl(database)


class ApiTest(unittest.TestCase):

    def setUp(self):
        handler = create_handler(UserService(create_repository()), TokenService('secreto-de-pruebas-0123456789abcdef'))
        handler.log_message = lambda *args: None
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, data=None, token=None):
        connection = HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = f'Bearer {token}'
        connection.request(method, path, None if data is None else json.dumps(data), headers)
        response = connection.getresponse()
        body = response.read()
        connection.close()
        return response.status, json.loads(body) if body else None

    def login(self, user):
        self.assertEqual(self.request('POST', '/users', user)[0], 201)
        status, body = self.request('POST', '/login', user)
        self.assertEqual(status, 200)
        return body['user']['id'], body['token']

    def test_register_and_login(self):
        user_id, token = self.login(ANA)
        status, body = self.request('GET', f'/users/{user_id}', token=token)
        self.assertEqual((status, body['email'], body['pais']), (200, 'ana@example.com', 'Perú'))
        self.assertNotIn('password', body)
        self.assertEqual(self.request('POST', '/users', ANA)[0], 409)

    def test_login_rejects_bad_credentials(self):
        self.login(ANA)
        self.assertEqual(self.request('POST', '/login', {**ANA, 'password': 'otra-clave'})[0], 401)
        self.assertEqual(self.request('POST', '/login', {'email': 'nadie@example.com', 'password': 'x'})[0], 401)

    def test_validation(self):
        for data in ({}, {**ANA, 'edad': 'abc'}, {**ANA, 'password': 'corta'}, {**ANA, 'email': 'sin-arroba'}, []):
            self.assertEqual(self.request('POST', '/users', data)[0], 400)

    def test_private_routes_need_a_token(self):
        self.assertEqual(self.request('GET', '/users')[0], 401)
        self.assertEqual(self.request('DELETE', '/users/1')[0], 401)
        self.assertEqual(self.request('GET', '/users', token='falso')[0], 401)
        self.assertEqual(self.request('GET', '/otra')[0], 404)

    def test_users_only_change_their_own_account(self):
        ana, token = self.login(ANA)
        luis, _ = self.login(LUIS)
        self.assertEqual(self.request('PUT', f'/users/{luis}', {'pais': 'Chile'}, token)[0], 403)
        self.assertEqual(self.request('DELETE', f'/users/{luis}', token=token)[0], 403)

        status, body = self.request('PUT', f'/users/{ana}', {'pais': 'Chile', 'password': 'nueva-clave'}, token)
        self.assertEqual((status, body['pais'], body['username']), (200, 'Chile', 'Ana'))
        self.assertEqual(self.request('POST', '/login', {**ANA, 'password': 'nueva-clave'})[0], 200)

        self.assertEqual(len(self.request('GET', '/users', token=token)[1]), 2)
        self.assertEqual(self.request('DELETE', f'/users/{ana}', token=token), (204, None))
        self.assertEqual(self.request('GET', f'/users/{ana}', token=token)[0], 404)


if __name__ == '__main__':
    unittest.main()
