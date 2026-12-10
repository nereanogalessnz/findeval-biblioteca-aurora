import sys
import types
import importlib
import os
import pytest
from werkzeug.security import generate_password_hash

@pytest.fixture
def real(tmp_path, monkeypatch):
    config = types.ModuleType("config")
    config.DB = {
        "host": os.environ["TEST_DB_HOST"],
        "user": "aurora_test",
        "password": os.environ["TEST_DB_PASSWORD"],
        "database": "biblioteca_test",
        "connect_timeout": 5
    }
    config.REDIS_URL = os.environ["TEST_REDIS_URL"]
    config.SECRETS = {"SECRET_KEY": "solo-testing"}
    config.TMP_PORTADAS = str(tmp_path)

    monkeypatch.setitem(sys.modules, "config", config)
    monkeypatch.delitem(sys.modules, "app", raising=False)

    m = importlib.import_module("app")
    m.app.config["TESTING"] = True

    m.consulta(
        "INSERT INTO usuarios (email,password,nombre,rol) "
        "VALUES (%s,%s,%s,%s) "
        "ON DUPLICATE KEY UPDATE password=VALUES(password)",
        ("integracion@demo.es",
         generate_password_hash("PruebaIntegracion2026!"),
         "Usuario Test", "bibliotecaria")
    )

    m.cache.delete("rate:login:192.168.150.10")

    yield m

    m.POOL.close()
    m.cache.close()
    sys.modules.pop("app", None)

@pytest.fixture
def sesion(real):
    c = real.app.test_client()
    origen = {"REMOTE_ADDR": "192.168.150.10"}
    r = c.post("/api/login", json={
        "email": "integracion@demo.es",
        "password": "PruebaIntegracion2026!"
    }, environ_overrides=origen)
    assert r.status_code == 200
    token = r.json["token"]
    yield c, origen, {"Authorization": "Bearer " + token}
    real.cache.delete("session:" + token)

def test_mariadb_real(real):
    filas = real.consulta("SELECT * FROM socios")
    assert len(filas) >= 1

def test_redis_real(real):
    assert real.cache.ping()

def test_login_real(real, sesion):
    c, origen, headers = sesion
    token = headers["Authorization"][7:]
    assert real.cache.get("session:" + token) == b"integracion@demo.es"

def test_socios_real(sesion):
    c, origen, headers = sesion
    r = c.get("/api/socios", headers=headers,
              environ_overrides=origen)
    assert r.status_code == 200
    assert any(s["nombre"] == "Socio Prueba" for s in r.json)

def test_vencidos_real(sesion):
    c, origen, headers = sesion
    r = c.get("/api/vencidos", headers=headers,
              environ_overrides=origen)
    assert r.status_code == 200
    assert len(r.json) >= 1

def test_logout_real(sesion):
    c, origen, headers = sesion
    r = c.post("/api/logout", headers=headers,
               environ_overrides=origen)
    assert r.status_code == 200
    r = c.get("/api/socios", headers=headers,
              environ_overrides=origen)
    assert r.status_code == 401
