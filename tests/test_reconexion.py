from unittest.mock import MagicMock
import pymysql


def test_conexion_cerrada(backend, monkeypatch):
    backend.POOL.open = False
    nueva = MagicMock()
    conectar = MagicMock(return_value=nueva)
    monkeypatch.setattr(pymysql, "connect", conectar)

    backend.consulta("SELECT 1")

    conectar.assert_called_once()
    assert backend.POOL is nueva


def test_conexion_interrumpida(backend, monkeypatch):
    backend.POOL.open = True
    backend.POOL.ping.side_effect = pymysql.err.Error(
        "Already closed"
    )

    anterior = backend.POOL

    def cerrar():
        anterior.open = False

    anterior.close.side_effect = cerrar
    nueva = MagicMock()
    conectar = MagicMock(return_value=nueva)
    monkeypatch.setattr(pymysql, "connect", conectar)

    backend.consulta("SELECT 1")

    conectar.assert_called_once()
    assert backend.POOL is nueva


def test_mariadb_no_disponible(
    backend, cliente, origen, autorizado, monkeypatch
):
    backend.POOL.open = False

    conectar = MagicMock(
        side_effect=pymysql.err.OperationalError(
            2003, "Conexion rechazada"
        )
    )
    monkeypatch.setattr(pymysql, "connect", conectar)

    r = cliente.get(
        "/api/socios",
        headers=autorizado,
        environ_overrides=origen
    )

    assert r.status_code == 503
    assert r.is_json
