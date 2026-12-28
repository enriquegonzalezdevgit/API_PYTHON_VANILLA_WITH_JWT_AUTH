from datetime import datetime, timedelta, timezone

import jwt


class TokenService:

    def __init__(self, secret, lifetime=timedelta(hours=1)):
        self.secret = secret
        self.lifetime = lifetime

    def generate(self, user_id):
        payload = {'sub': str(user_id), 'exp': datetime.now(timezone.utc) + self.lifetime}
        return jwt.encode(payload, self.secret, algorithm='HS256')

    def verify(self, token):
        """Devuelve el id del usuario, o None si el token no es válido."""
        try:
            return int(jwt.decode(token, self.secret, algorithms=['HS256'])['sub'])
        except (jwt.InvalidTokenError, KeyError, ValueError):
            return None
