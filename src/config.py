import os

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/my_db')
JWT_SECRET = os.getenv('JWT_SECRET', '')
PORT = int(os.getenv('PORT', '8000'))
