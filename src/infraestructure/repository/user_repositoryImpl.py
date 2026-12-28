from psycopg2 import errors, sql

from domain.errors import DuplicateEmailError
from domain.repository.user_repository import UserRepository
from domain.user import User

COLUMNS = 'id, username, edad, sexo, pais, email, password'


class UserRepositoryImpl(UserRepository):

    def __init__(self, database):
        self.database = database

    def _fetch_one(self, query, params):
        try:
            with self.database.cursor() as cursor:
                cursor.execute(query, params)
                row = cursor.fetchone()
        except errors.UniqueViolation:
            raise DuplicateEmailError('El email ya está registrado') from None
        return User(**row) if row else None

    def get_all(self):
        with self.database.cursor() as cursor:
            cursor.execute(f'SELECT {COLUMNS} FROM users ORDER BY id')
            return [User(**row) for row in cursor.fetchall()]

    def get_by_id(self, user_id):
        return self._fetch_one(f'SELECT {COLUMNS} FROM users WHERE id = %s', (user_id,))

    def get_by_email(self, email):
        return self._fetch_one(f'SELECT {COLUMNS} FROM users WHERE email = %s', (email,))

    def create(self, data):
        query = sql.SQL('INSERT INTO users ({}) VALUES ({}) RETURNING ' + COLUMNS).format(
            sql.SQL(', ').join(map(sql.Identifier, data)),
            sql.SQL(', ').join(sql.Placeholder() * len(data)),
        )
        return self._fetch_one(query, list(data.values()))

    def update(self, user_id, data):
        query = sql.SQL('UPDATE users SET {} WHERE id = %s RETURNING ' + COLUMNS).format(
            sql.SQL(', ').join(sql.SQL('{} = %s').format(sql.Identifier(field)) for field in data),
        )
        return self._fetch_one(query, [*data.values(), user_id])

    def delete(self, user_id):
        with self.database.cursor() as cursor:
            cursor.execute('DELETE FROM users WHERE id = %s', (user_id,))
            return cursor.rowcount > 0
