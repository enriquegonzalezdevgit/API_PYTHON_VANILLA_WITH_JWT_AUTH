from http.server import ThreadingHTTPServer

import config
from application.user_service import UserService
from infraestructure.database import Database
from infraestructure.repository.user_repositoryImpl import UserRepositoryImpl
from routes.user_routes import create_handler
from utils.tokens import TokenService


def run():
    if len(config.JWT_SECRET) < 32:
        raise SystemExit('Define JWT_SECRET con al menos 32 caracteres (consulta el README)')

    database = Database(config.DATABASE_URL)
    database.create_schema()

    handler = create_handler(UserService(UserRepositoryImpl(database)), TokenService(config.JWT_SECRET))
    server = ThreadingHTTPServer(('', config.PORT), handler)
    print(f'Servidor en http://localhost:{config.PORT}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == '__main__':
    run()
