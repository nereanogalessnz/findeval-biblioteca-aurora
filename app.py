"""Biblioteca Aurora — API de socios y préstamos.

Este código contiene vulnerabilidades DELIBERADAS con fines didácticos
(práctica de fin de evaluación). No desplegar nunca fuera del laboratorio.
"""
import datetime
import os
import json
import hashlib
import smtplib
from email.message import EmailMessage
import secrets

import pymysql
import redis
import requests
from flask import Flask, jsonify, request
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash, check_password_hash

from config import DB, REDIS_URL, SECRETS, TMP_PORTADAS

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
app.secret_key = SECRETS["SECRET_KEY"]       # sesiones firmadas de Flask
cache = redis.Redis.from_url(REDIS_URL)

POOL = pymysql.connect(**DB, cursorclass=pymysql.cursors.DictCursor)

PORTADAS = TMP_PORTADAS



def limite_intentos(clave, maximo, segundos):
    contador = cache.eval(
        "local n = redis.call('INCR', KEYS[1]); "
        "if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end; "
        "return n",
        1, clave, segundos
    )
    return contador <= maximo

def consulta(sql, params=()):
    global POOL

    if POOL.open:
        try:
            POOL.ping()
        except pymysql.err.Error:
            if POOL.open:
                POOL.close()

    if not POOL.open:
        POOL = pymysql.connect(
            **DB,
            cursorclass=pymysql.cursors.DictCursor
        )

    try:
        with POOL.cursor() as cur:
            cur.execute(sql, params)
            resultado = cur.fetchall()
        POOL.commit()
        return resultado
    except Exception:
        if POOL.open:
            try:
                POOL.rollback()
            except pymysql.err.Error:
                pass
        raise


@app.errorhandler(pymysql.err.OperationalError)
@app.errorhandler(pymysql.err.InterfaceError)
def error_base_datos(error):
    app.logger.error("Error de conexion con MariaDB")
    return jsonify(error="Base de datos temporalmente no disponible"), 503


@app.before_request
def restringir_acceso():
    origen = request.environ.get(
        "werkzeug.proxy_fix.orig", {}
    ).get("REMOTE_ADDR", request.remote_addr)

    if request.path == "/api/salud":
        return None

    if origen != "192.168.150.10":
        return jsonify(error="Acceso restringido"), 403

@app.get("/api/salud")
def salud():
    return jsonify(ok=True, servicio="aurora-api")


@app.get("/api/socios")
def socios():
    if not token_actual():
        return jsonify(error="No autorizado"), 401
    return jsonify(consulta("SELECT id, nombre, email FROM socios"))


@app.post("/api/login")
def login():
    if not limite_intentos("rate:login:" + request.remote_addr, 5, 900):
        return jsonify(error="Demasiados intentos"), 429
    datos = request.get_json(force=True)
    filas = consulta("SELECT id, nombre, email, password FROM usuarios WHERE email = %s", (datos.get("email"),))
    if not filas or not check_password_hash(filas[0]["password"], datos.get("password", "")):
        return jsonify(error="Credenciales inválidas"), 401
    token = secrets.token_urlsafe(32)
    cache.setex("session:" + token, 3600, filas[0]["email"])
    return jsonify(token=token, usuario=filas[0]["nombre"])


def token_actual():
    h = request.headers.get("Authorization", "")
    if not h.startswith("Bearer "):
        return None
    token = h[7:]
    correo = cache.get("session:" + token)
    return correo.decode("utf-8") if correo else None



def rol_actual():
    correo = token_actual()
    if not correo:
        return None
    filas = consulta(
        "SELECT rol FROM usuarios WHERE email = %s",
        (correo,)
    )
    return filas[0]["rol"] if filas else None


@app.get("/api/prestamo/<int:id_>")
def prestamo(id_):
    if not token_actual():
        return jsonify(error="No autorizado"), 401
    filas = consulta(
        "SELECT p.id, p.titulo, p.vence, p.socio_id, s.email FROM prestamos p "
        "JOIN socios s ON s.id = p.socio_id WHERE p.id = %s", (id_,)
    )
    if not filas:
        return jsonify(error="Préstamo no encontrado"), 404
    return jsonify(filas[0])


def guardar_preferencias(email, prefs):
    """Guarda las preferencias del socio en la sesión en Redis (viven hasta que caducan)."""
    clave = "prefs:" + email
    cache.setex(clave, 3600, json.dumps(prefs))


@app.post("/api/preferencias")
def preferencias():
    if not token_actual():
        return jsonify(error="No autorizado"), 401
    datos = request.get_json(force=True)
    correo = datos.get("email") or "socio@aurora.madrid"
    guardar_preferencias(correo, datos)
    return jsonify(ok=True)


@app.get("/api/preferencias/<string:correo>")
def leer_preferencias(correo):
    if not token_actual():
        return jsonify(error="No autorizado"), 401
    bruto = cache.get("prefs:" + correo)
    if not bruto:
        return jsonify(error="Sin preferencias guardadas"), 404
    return jsonify(json.loads(bruto))


@app.post("/api/importar-catalogo")
def importar_catalogo():
    if not token_actual():
        return jsonify(error="No autorizado"), 401
    if rol_actual() != "bibliotecaria":
        return jsonify(error="Acceso denegado"), 403
    """Descarga un catálogo externo sugerido por el bibliotecario y devuelve un resumen."""
    datos = request.get_json(silent=True) or {}
    url = datos.get("url", "https://catalogo.ejemplo/lista")

    permitidas = {"https://catalogo.ejemplo/lista"}

    if not isinstance(url, str) or url not in permitidas:
        return jsonify(error="URL no permitida"), 400

    try:
        r = requests.get(url, timeout=5, allow_redirects=False)
        return jsonify(status=r.status_code, inicio=r.text[:300])
    except requests.RequestException:
        return jsonify(error="Catalogo no disponible"), 502



def enviar_reset(correo, token):
    mensaje = EmailMessage()
    mensaje["Subject"] = "Biblioteca Aurora - Recuperacion de password"
    mensaje["From"] = os.environ["SMTP_FROM"]
    mensaje["To"] = correo
    mensaje.set_content(
        f"Tu codigo de recuperacion es: {token}. "
        "Caduca en 15 minutos."
    )

    with smtplib.SMTP(
        os.environ["SMTP_HOST"],
        int(os.environ["SMTP_PORT"]),
        timeout=10
    ) as smtp:
        smtp.send_message(mensaje)

@app.post("/api/reset")
def pedir_reset():
    if not limite_intentos("rate:pedir_reset:" + request.remote_addr, 3, 900):
        return jsonify(error="Demasiados intentos"), 429
    datos = request.get_json(silent=True) or {}
    correo = datos.get("email")

    if not isinstance(correo, str) or not correo:
        return jsonify(error="Email obligatorio"), 400

    filas = consulta(
        "SELECT id FROM usuarios WHERE email = %s",
        (correo,)
    )

    if filas:
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        consulta("DELETE FROM tokens_reset WHERE email = %s", (correo,))
        consulta(
            "INSERT INTO tokens_reset (email, token, creado) VALUES (%s, %s, NOW())",
            (correo, token_hash)
        )
        try:
            enviar_reset(correo, token)
        except (OSError, smtplib.SMTPException):
            app.logger.error("Error en el envio de recuperacion")


    return jsonify(ok=True, aviso="Si el correo existe, se enviara un codigo")


@app.post("/api/reset/confirmar")
def confirmar_reset():
    if not limite_intentos("rate:confirmar_reset:" + request.remote_addr, 5, 900):
        return jsonify(error="Demasiados intentos"), 429
    datos = request.get_json(silent=True) or {}

    if not isinstance(datos, dict):
        return jsonify(error="Datos invalidos"), 400

    correo = datos.get("email")
    token = datos.get("token")
    nueva = datos.get("nueva")

    if not all(isinstance(v, str) and v for v in (correo, token, nueva)):
        return jsonify(error="Datos incompletos"), 400

    if not 12 <= len(nueva) <= 128:
        return jsonify(error="Password entre 12 y 128 caracteres"), 400

    token_hash = hashlib.sha256(token.encode()).hexdigest()

    conn = pymysql.connect(**DB)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM tokens_reset WHERE email=%s AND token=%s "
                "AND creado >= NOW() - INTERVAL 15 MINUTE",
                (correo, token_hash)
            )

            if cur.rowcount != 1:
                conn.rollback()
                return jsonify(error="Codigo incorrecto o caducado"), 400

            cur.execute(
                "UPDATE usuarios SET password=%s WHERE email=%s",
                (generate_password_hash(nueva), correo)
            )

            cur.execute(
                "DELETE FROM tokens_reset WHERE email=%s",
                (correo,)
            )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    for clave in cache.scan_iter("session:*"):
        valor = cache.get(clave)
        if valor == correo.encode("utf-8"):
            cache.delete(clave)

    return jsonify(ok=True)


@app.post("/api/portada/<int:socio_id>")
def subir_portada(socio_id):
    if not token_actual():
        return jsonify(error="No autorizado"), 401
    if rol_actual() != "bibliotecaria":
        return jsonify(error="Acceso denegado"), 403
    """El socio sube la foto que se muestra en su carnet impreso."""
    datos = request.get_data()
    if len(datos) > 2 * 1024 * 1024:
        return jsonify(error="Archivo demasiado grande"), 413

    if not datos.startswith(bytes.fromhex("ffd8ff")):
        return jsonify(error="Formato no permitido"), 400

    os.makedirs(PORTADAS, exist_ok=True)
    nombre = f"portada-{socio_id}.jpg"
    destino = os.path.join(PORTADAS, nombre)

    with open(destino, "wb") as f:
        f.write(datos)

    return jsonify(ok=True, guardado=nombre)


@app.get("/api/vencidos")
def vencidos():
    if not token_actual():
        return jsonify(error="No autorizado"), 401
    hoy = datetime.date.today().isoformat()
    filas = consulta("SELECT id, socio_id, titulo, vence FROM prestamos WHERE vence < %s", (hoy,))
    return jsonify(filas)



@app.post("/api/logout")
def logout():
    if not token_actual():
        return jsonify(error="No autorizado"), 401
    token = request.headers.get("Authorization")[7:]
    cache.delete("session:" + token)
    return jsonify(ok=True)


if __name__ == "__main__":
    # Muestra las trazas en pantalla cuando algo falla
    app.run(host="0.0.0.0", port=5000, debug=False)
