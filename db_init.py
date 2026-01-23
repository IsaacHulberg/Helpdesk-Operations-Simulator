import sqlite3
from pathlib import Path

DB_PATH = Path("helpdesk.db")
SCHEMA_PATH = Path("schema.sql")

def main():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")

    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema)

    conn.commit()
    conn.close()
    print("✅ Created/updated database:", DB_PATH.resolve())

if __name__ == "__main__":
    main()
