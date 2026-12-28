from domain.errors import ValidationError
from domain.repository.user_repository import UserRepository
from utils.passwords import hash_password, verify_password

FIELDS = ('username', 'edad', 'sexo', 'pais', 'email', 'password')


class UserService:

    def __init__(self, repository: UserRepository):
        self.repository = repository

    def get_users(self):
        return self.repository.get_all()

    def get_user_by_id(self, user_id):
        return self.repository.get_by_id(user_id)

    def create_user(self, data):
        missing = [field for field in FIELDS if not data.get(field)]
        if missing:
            raise ValidationError('Faltan campos: ' + ', '.join(missing))
        return self.repository.create(self._clean(data))

    def update_user(self, user_id, data):
        changes = self._clean(data)
        if not changes:
            raise ValidationError('No hay campos para actualizar')
        return self.repository.update(user_id, changes)

    def delete_user(self, user_id):
        return self.repository.delete(user_id)

    def authenticate(self, email, password):
        user = self.repository.get_by_email(str(email or '').strip().lower())
        if user and verify_password(str(password or ''), user.password):
            return user
        return None

    @staticmethod
    def _clean(data):
        """Valida los campos conocidos, descarta los demás y cifra la contraseña."""
        clean = {field: data[field] for field in FIELDS if field in data}
        for field, value in clean.items():
            if field == 'edad':
                try:
                    clean[field] = int(value)
                except (TypeError, ValueError):
                    raise ValidationError('edad debe ser un número') from None
                if not 0 < clean[field] < 150:
                    raise ValidationError('edad no es válida')
            elif not isinstance(value, str) or not value.strip():
                raise ValidationError(f'{field} no puede estar vacío')
            elif field != 'password':
                clean[field] = value.strip()
        if 'email' in clean:
            clean['email'] = clean['email'].lower()
            if '@' not in clean['email']:
                raise ValidationError('email no es válido')
        if 'password' in clean:
            # bcrypt solo admite 72 bytes
            if not 8 <= len(clean['password'].encode()) <= 72:
                raise ValidationError('password debe tener entre 8 y 72 caracteres')
            clean['password'] = hash_password(clean['password'])
        return clean
