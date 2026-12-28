from dataclasses import asdict, dataclass


@dataclass
class User:
    id: int
    username: str
    edad: int
    sexo: str
    pais: str
    email: str
    password: str  # hash de bcrypt, nunca la contraseña original

    def to_public_dict(self):
        """Datos que se pueden devolver al cliente."""
        data = asdict(self)
        del data['password']
        return data
