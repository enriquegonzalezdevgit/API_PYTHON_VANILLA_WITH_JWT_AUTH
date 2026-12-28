import json
import re
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qsl, urlsplit

from domain.errors import DuplicateEmailError, ValidationError

MAX_BODY = 64 * 1024
USER_PATH = re.compile(r'^/users/(\d{1,9})$')


class HTTPError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def create_handler(service, tokens):
    """Crea el manejador HTTP con sus dependencias ya resueltas."""

    class UserHandler(BaseHTTPRequestHandler):

        def do_GET(self):
            self._dispatch({'/users': self._list}, self._detail)

        def do_POST(self):
            self._dispatch({'/users': self._create, '/login': self._login})

        def do_PUT(self):
            self._dispatch({}, self._update)

        def do_DELETE(self):
            self._dispatch({}, self._delete)

        # --- Acciones -----------------------------------------------------

        def _list(self):
            self._authenticate()
            self._send(200, [user.to_public_dict() for user in service.get_users()])

        def _detail(self, user_id):
            self._authenticate()
            self._send_user(service.get_user_by_id(user_id))

        def _create(self):
            self._send(201, service.create_user(self._read_body()).to_public_dict())

        def _login(self):
            data = self._read_body()
            user = service.authenticate(data.get('email'), data.get('password'))
            if not user:
                raise HTTPError(401, 'Email o contraseña incorrectos')
            self._send(200, {'token': tokens.generate(user.id), 'user': user.to_public_dict()})

        def _update(self, user_id):
            self._authenticate(owner=user_id)
            self._send_user(service.update_user(user_id, self._read_body()))

        def _delete(self, user_id):
            self._authenticate(owner=user_id)
            if not service.delete_user(user_id):
                raise HTTPError(404, 'Usuario no encontrado')
            self._send(204)

        # --- Utilidades ---------------------------------------------------

        def _dispatch(self, routes, user_action=None):
            path = urlsplit(self.path).path
            try:
                match = USER_PATH.match(path)
                if path in routes:
                    routes[path]()
                elif match and user_action:
                    user_action(int(match[1]))
                else:
                    raise HTTPError(404, 'Ruta no encontrada')
            except HTTPError as error:
                self._send(error.status, {'message': str(error)})
            except ValidationError as error:
                self._send(400, {'message': str(error)})
            except DuplicateEmailError as error:
                self._send(409, {'message': str(error)})
            except Exception as error:
                self.log_error('Error interno: %r', error)
                self._send(500, {'message': 'Error interno del servidor'})

        def _authenticate(self, owner=None):
            scheme, _, token = self.headers.get('Authorization', '').partition(' ')
            user_id = tokens.verify(token) if scheme.lower() == 'bearer' else None
            if user_id is None:
                raise HTTPError(401, 'Token ausente o no válido')
            if owner is not None and owner != user_id:
                raise HTTPError(403, 'Solo puedes modificar tu propia cuenta')

        def _read_body(self):
            try:
                length = int(self.headers.get('Content-Length', 0))
            except ValueError:
                length = -1
            if not 0 <= length <= MAX_BODY:
                # No se lee el cuerpo, así que la conexión no se puede reutilizar
                self.close_connection = True
                raise HTTPError(413, 'Cuerpo de la petición no válido')
            try:
                body = self.rfile.read(length).decode('utf-8')
                if self.headers.get_content_type() == 'application/x-www-form-urlencoded':
                    return dict(parse_qsl(body))
                data = json.loads(body)
            except ValueError:
                data = None
            if not isinstance(data, dict):
                raise HTTPError(400, 'El cuerpo debe ser un objeto JSON')
            return data

        def _send_user(self, user):
            if not user:
                raise HTTPError(404, 'Usuario no encontrado')
            self._send(200, user.to_public_dict())

        def _send(self, status, data=None):
            body = b'' if data is None else json.dumps(data, ensure_ascii=False).encode()
            self.send_response(status)
            if data is not None:
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return UserHandler
