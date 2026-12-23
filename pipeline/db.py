"""Connect to the database. Without a setting it uses SQL Server LocalDB on this PC.

For Azure SQL Database, set SQLSERVER to the full connection, for example:
Server=tcp:NAME.database.windows.net,1433;Database=parcels;Authentication=ActiveDirectoryDefault;Encrypt=yes
"""
import os
import re
from pathlib import Path

import mssql_python

ROOT = Path(__file__).resolve().parent.parent
SERVER = os.environ.get("SQLSERVER", r"Server=(localdb)\parcels;Trusted_Connection=yes;Encrypt=no")
NAMED = "database=" in SERVER.lower()                      # in Azure the database is made in the portal first


def connect(database="parcels"):
    return mssql_python.connect(SERVER if NAMED else f"{SERVER};Database={database};", autocommit=True)


def ready():
    """Make the database if needed, then the tables, the procedure and the views."""
    if not NAMED:
        connect("master").cursor().execute("if db_id('parcels') is null create database parcels")
    con = connect()
    cur = con.cursor()
    for f in sorted((ROOT / "sql").glob("0*.sql")):
        for piece in re.split(r"(?im)^\s*go\s*$", f.read_text(encoding="utf-8")):
            cur.execute(piece)
    return con
