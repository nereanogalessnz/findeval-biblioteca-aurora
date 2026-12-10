import hashlib
from unittest.mock import MagicMock

def test_reset_sin_email(cliente, origen):
    r = cliente.post("/api/reset", json={},
                     environ_overrides=origen)
    assert r.status_code == 400

def test_reset_correo_inexistente(
    backend, cliente, origen, monkeypatch
):
    monkeypatch.setattr(backend, "consulta", lambda *a: [])
    r = cliente.post("/api/reset",
        json={"email": "inexistente@demo.es"},
        environ_overrides=origen)
    assert r.status_code == 200
    assert r.json["ok"] is True

def test_reset_token_hash(
    backend, cliente, origen, monkeypatch
):
    consulta = MagicMock(side_effect=[[{"id": 1}], [], []])
    correo = MagicMock()
    monkeypatch.setattr(backend, "consulta", consulta)
    monkeypatch.setattr(backend, "enviar_reset", correo)

    r = cliente.post("/api/reset",
        json={"email": "test@demo.es"},
        environ_overrides=origen)

    assert r.status_code == 200
    token = correo.call_args.args[1]
    guardado = consulta.call_args_list[2].args[1][1]
    assert len(token) == 43
    assert guardado != token
    assert guardado == hashlib.sha256(token.encode()).hexdigest()

def test_reset_password_corta(cliente, origen):
    r = cliente.post("/api/reset/confirmar",
        json={"email": "test@demo.es",
              "token": "prueba",
              "nueva": "123"},
        environ_overrides=origen)
    assert r.status_code == 400

def test_reset_datos_incompletos(cliente, origen):
    r = cliente.post("/api/reset/confirmar",
        json={}, environ_overrides=origen)
    assert r.status_code == 400

def test_reset_limite(
    backend, cliente, origen, monkeypatch
):
    monkeypatch.setattr(backend, "consulta", lambda *a: [])
    for i in range(3):
        r = cliente.post("/api/reset",
            json={"email": "test@demo.es"},
            environ_overrides=origen)
        assert r.status_code == 200
    r = cliente.post("/api/reset",
        json={"email": "test@demo.es"},
        environ_overrides=origen)
    assert r.status_code == 429
