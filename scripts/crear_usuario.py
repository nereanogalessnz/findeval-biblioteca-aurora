import getpass
import pymysql
from werkzeug.security import generate_password_hash
from config import DB

email = input("Correo: ").strip()
nombre = input("Nombre: ").strip()
rol = input("Rol (bibliotecaria/auxiliar): ").strip()

if rol not in ("bibliotecaria", "auxiliar"):
    raise SystemExit("Rol no permitido")

password = getpass.getpass("Password: ")
confirmacion = getpass.getpass("Repetir password: ")

if password != confirmacion:
    raise SystemExit("Las passwords no coinciden")

if not 12 <= len(password) <= 128:
    raise SystemExit("Password entre 12 y 128 caracteres")

conn = pymysql.connect(**DB)

try:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO usuarios (email, nombre, rol, password) "
            "VALUES (%s, %s, %s, %s)",
            (email, nombre, rol, generate_password_hash(password))
        )
    conn.commit()
    print("Usuario creado correctamente")
finally:
    conn.close()
