import os

SECRETS = {
    "SECRET_KEY": os.environ["SECRET_KEY"],
    "SMTP": {
        "host": os.getenv("SMTP_HOST", ""),
        "user": os.getenv("SMTP_USER", ""),
        "password": os.getenv("SMTP_PASSWORD", "")
    }
}

DB = {
    "host": os.getenv("DB_HOST", "192.168.180.10"),
    "user": os.getenv("DB_USER", "aurora"),
    "password": os.environ["DB_PASSWORD"],
    "database": os.getenv("DB_NAME", "biblioteca")
}

REDIS_URL = os.environ["REDIS_URL"]

TMP_PORTADAS = "/var/lib/aurora/tmp"
