"""Provision a new local demo without editing SQL or entering a password on the command line."""

import getpass
from pathlib import Path
import subprocess, sys, secrets
import pymysql

if Path(".env").exists():
    raise SystemExit("Existing .env found. Follow README for manual setup.")
password = secrets.token_hex(24)
secret = secrets.token_urlsafe(48)
config = (
    Path(".env.example")
    .read_text()
    .replace("CHANGE_PASSWORD", password)
    .replace("REPLACE", secret)
)
with pymysql.connect(
    user="root",
    host="127.0.0.1",
    password=getpass.getpass("Local MySQL root password: "),
) as c:
    with c.cursor() as cur:
        cur.execute(
            "SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='hostelease'"
        )
        if cur.fetchone():
            raise SystemExit(
                "Existing hostelease database. Choose an empty instance or see README."
            )
        cur.execute(
            "SELECT User FROM mysql.user WHERE User='hostel' AND Host='127.0.0.1'"
        )
        if cur.fetchone():
            raise SystemExit("Existing hostel database user. Use manual setup.")
        for statement in Path("init.sql").read_text().splitlines():
            cur.execute(statement.replace("CHANGE_PASSWORD", password))
with open(".env", "x") as file:
    file.write(config)
subprocess.run([sys.executable, "seed.py", "--campus"], check=True)
