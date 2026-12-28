# API de usuarios en Python sin framework, con JWT

API REST construida solo con `http.server` de la biblioteca estándar. Está organizada por capas (dominio, aplicación, infraestructura y rutas) y usa PostgreSQL, contraseñas cifradas con bcrypt y autenticación JWT.

## Endpoints

| Método | Ruta | Token | Descripción |
|---|---|---|---|
| POST | `/users` | No | Registrar un usuario |
| POST | `/login` | No | Obtener un token (dura 1 hora) |
| GET | `/users` | Sí | Listar usuarios |
| GET | `/users/<id>` | Sí | Ver un usuario |
| PUT | `/users/<id>` | Sí | Actualizar la cuenta propia |
| DELETE | `/users/<id>` | Sí | Eliminar la cuenta propia |

Acepta JSON y formularios `application/x-www-form-urlencoded`. El token se envía en `Authorization: Bearer <token>`.

```bash
curl -X POST localhost:8000/users -H 'Content-Type: application/json' \
  -d '{"username":"Ana","edad":30,"sexo":"F","pais":"Perú","email":"ana@example.com","password":"clave-segura"}'
```

## Puesta en marcha

Requiere Python 3.8 o superior y PostgreSQL.

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # completa JWT_SECRET
set -a && source .env && set +a
python src/main.py
```

La tabla `users` se crea al arrancar.

## Pruebas

```bash
python -m unittest discover tests
```

Usan un repositorio en memoria. Con `TEST_DATABASE_URL` se ejecutan contra PostgreSQL; esa base debe ser exclusiva para pruebas, porque se vacía.

## Estructura

```
src/
├── domain/           Entidad User, errores e interfaz del repositorio
├── application/      Casos de uso y validación
├── infraestructure/  Conexión y repositorio PostgreSQL
├── routes/           Manejador HTTP
└── utils/            Contraseñas y tokens
```
