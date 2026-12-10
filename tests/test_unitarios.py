import json
from werkzeug.security import (
    generate_password_hash, check_password_hash
)

def test_password_hash():
    password = "PasswordPrueba2026!"
    resultado = generate_password_hash(password)
    assert resultado != password
    assert check_password_hash(resultado, password)
    assert not check_password_hash(resultado, "incorrecta")

def test_token_valido(backend, autorizado):
    with backend.app.test_request_context(headers=autorizado):
        assert backend.token_actual() == "test@aurora.madrid"

def test_token_invalido(backend):
    with backend.app.test_request_context(
        headers={"Authorization": "Bearer incorrecto"}
    ):
        assert backend.token_actual() is None

def test_sin_token(backend):
    with backend.app.test_request_context():
        assert backend.token_actual() is None

def test_rate_limiting(backend):
    for i in range(5):
        assert backend.limite_intentos("prueba", 5, 900)
    assert not backend.limite_intentos("prueba", 5, 900)

def test_caducidad_rate_limiting(backend):
    backend.limite_intentos("prueba", 5, 900)
    assert 0 < backend.cache.ttl("prueba") <= 900

def test_preferencias_json(backend):
    datos = {"tema": "oscuro"}
    backend.guardar_preferencias("test@aurora.madrid", datos)
    bruto = backend.cache.get("prefs:test@aurora.madrid")
    assert json.loads(bruto) == datos

def test_preferencias_caducidad(backend):
    backend.guardar_preferencias("test@aurora.madrid", {})
    assert 0 < backend.cache.ttl("prefs:test@aurora.madrid") <= 3600

def test_token_caducado(backend):
    backend.cache.set("session:caducado", "test@aurora.madrid")
    backend.cache.expire("session:caducado", 0)
    with backend.app.test_request_context(
        headers={"Authorization": "Bearer caducado"}
    ):
        assert backend.token_actual() is None
