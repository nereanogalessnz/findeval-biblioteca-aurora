from werkzeug.security import generate_password_hash

def test_salud(cliente):
    r = cliente.get("/api/salud")
    assert r.status_code == 200
    assert r.json["ok"] is True

def test_aislamiento(cliente):
    r = cliente.get("/api/socios")
    assert r.status_code == 403

def test_ip_falsificada(cliente):
    r = cliente.get("/api/socios", headers={
        "X-Forwarded-For": "192.168.150.10"
    })
    assert r.status_code == 403

def test_socios_sin_token(cliente, origen):
    r = cliente.get("/api/socios", environ_overrides=origen)
    assert r.status_code == 401

def test_login_incorrecto(backend, cliente, origen, monkeypatch):
    monkeypatch.setattr(backend, "consulta", lambda *a: [])
    r = cliente.post("/api/login", json={
        "email": "test@aurora.madrid",
        "password": "incorrecta"
    }, environ_overrides=origen)
    assert r.status_code == 401

def test_login_correcto(backend, cliente, origen, monkeypatch):
    monkeypatch.setattr(backend, "consulta", lambda *a: [{
        "id": 1,
        "nombre": "Usuario prueba",
        "email": "test@aurora.madrid",
        "password": generate_password_hash("Prueba2026!")
    }])
    r = cliente.post("/api/login", json={
        "email": "test@aurora.madrid",
        "password": "Prueba2026!"
    }, environ_overrides=origen)
    assert r.status_code == 200
    assert len(r.json["token"]) == 43
    assert backend.cache.get("session:" + r.json["token"])

def test_login_bloqueado(backend, cliente, origen, monkeypatch):
    monkeypatch.setattr(backend, "consulta", lambda *a: [])
    for i in range(5):
        r = cliente.post("/api/login", json={},
                         environ_overrides=origen)
        assert r.status_code == 401
    r = cliente.post("/api/login", json={},
                     environ_overrides=origen)
    assert r.status_code == 429

def test_socios_autorizado(backend, cliente, origen, autorizado, monkeypatch):
    monkeypatch.setattr(backend, "consulta", lambda *a: [
        {"id": 1, "nombre": "Socio prueba"}
    ])
    r = cliente.get("/api/socios", headers=autorizado,
                    environ_overrides=origen)
    assert r.status_code == 200
    assert len(r.json) == 1

def test_ssrf(backend, cliente, origen, autorizado, monkeypatch):
    monkeypatch.setattr(backend, "rol_actual", lambda: "bibliotecaria")
    def prohibido(*a, **kw):
        raise AssertionError("No debe realizar conexiones")
    monkeypatch.setattr(backend.requests, "get", prohibido)
    r = cliente.post("/api/importar-catalogo",
        json={"url": "http://127.0.0.1:5000/api/salud"},
        headers=autorizado, environ_overrides=origen)
    assert r.status_code == 400

def test_rol_restringido(backend, cliente, origen, autorizado, monkeypatch):
    monkeypatch.setattr(backend, "rol_actual", lambda: "auxiliar")
    r = cliente.post("/api/importar-catalogo",
        json={}, headers=autorizado, environ_overrides=origen)
    assert r.status_code == 403

def test_archivo_invalido(backend, cliente, origen, autorizado, monkeypatch):
    monkeypatch.setattr(backend, "rol_actual", lambda: "bibliotecaria")
    r = cliente.post("/api/portada/1", data=b"archivo invalido",
        headers=autorizado, environ_overrides=origen)
    assert r.status_code == 400

def test_archivo_grande(backend, cliente, origen, autorizado, monkeypatch):
    monkeypatch.setattr(backend, "rol_actual", lambda: "bibliotecaria")
    r = cliente.post("/api/portada/1", data=b"A" * (3 * 1024 * 1024),
        headers=autorizado, environ_overrides=origen)
    assert r.status_code == 413

def test_logout(backend, cliente, origen, autorizado):
    r = cliente.post("/api/logout", headers=autorizado,
                     environ_overrides=origen)
    assert r.status_code == 200
    assert backend.cache.get("session:token-prueba") is None
