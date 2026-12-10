#!/usr/bin/env python3
import os
import csv
import tempfile
import pymysql

DB = {"read_default_file": "/etc/aurora-informes/db.ini", "read_default_group": "client"}

DIRECTORIO = "/var/lib/aurora/informes"
SALIDA = os.path.join(DIRECTORIO, "vencidos.csv")

def main():
    os.umask(0o077)

    conn = pymysql.connect(
        **DB,
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT titulo, vence, socio_id "
                "FROM prestamos WHERE vence < CURDATE()"
            )
            filas = cur.fetchall()
    finally:
        conn.close()

    os.makedirs(DIRECTORIO, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        mode="w",
        dir=DIRECTORIO,
        encoding="utf-8",
        newline="",
        delete=False
    ) as f:
        temporal = f.name
        writer = csv.writer(f, delimiter=";")
        for fila in filas:
            writer.writerow([
                fila["titulo"],
                fila["vence"],
                fila["socio_id"]
            ])

    os.replace(temporal, SALIDA)
    print(f"Informe generado: {len(filas)} vencidos")

if __name__ == "__main__":
    main()
