from contextlib import contextmanager
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor

SCHEMA = Path(__file__).with_name('schema.sql')


class Database:

    def __init__(self, url):
        self.url = url

    @contextmanager
    def cursor(self):
        """Abre una conexión por operación; confirma al terminar o revierte si hay un error."""
        connection = psycopg2.connect(self.url)
        try:
            with connection, connection.cursor(cursor_factory=RealDictCursor) as cursor:
                yield cursor
        finally:
            connection.close()

    def create_schema(self):
        with self.cursor() as cursor:
            cursor.execute(SCHEMA.read_text(encoding='utf-8'))
