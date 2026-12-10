import sys
import types
import importlib
import pytest
import fakeredis
from unittest.mock import patch, MagicMock

@pytest.fixture
def backend(tmp_path, monkeypatch):
    config = types.ModuleType("config")
    config.DB = {}
    config.REDIS_URL = "redis://localhost:6379"
    config.SECRETS = {"SECRET_KEY": "clave-solo-testing"}
    config.TMP_PORTADAS = str(tmp_path)

    monkeypatch.setitem(sys.modules, "config", config)
    monkeypatch.delitem(sys.modules, "app", raising=False)

    cache = fakeredis.FakeRedis()

    with patch("pymysql.connect", return_value=MagicMock()):
        with patch("redis.Redis.from_url", return_value=cache):
            modulo = importlib.import_module("app")

    modulo.app.config["TESTING"] = True
    yield modulo
    sys.modules.pop("app", None)

@pytest.fixture
def cliente(backend):
    return backend.app.test_client()

@pytest.fixture
def origen():
    return {"REMOTE_ADDR": "192.168.150.10"}

@pytest.fixture
def autorizado(backend):
    backend.cache.setex(
        "session:token-prueba", 3600, "test@aurora.madrid"
    )
    return {"Authorization": "Bearer token-prueba"}
