import sqlite3
from datetime import datetime

DB_PATH = "helpdesk.db"

def now():
    return datetime.utcnow().isoformat(timespec="seconds")

def main():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # Insert requester user
    cur.execute("""
        INSERT INTO users (username, display_name, department, email)
        VALUES (?, ?, ?, ?)
    """, ("mchen", "Mike Chen", "Finance", "mchen@lab.local"))
    requester_id = cur.lastrowid

    # Insert agent
    cur.execute("""
        INSERT INTO agents (username, display_name, role)
        VALUES (?, ?, ?)
    """, ("ihulberg", "Isaac Hulberg", "agent"))
    assignee_id = cur.lastrowid

    # Insert asset
    cur.execute("""
        INSERT INTO assets (hostname, asset_type, location)
        VALUES (?, ?, ?)
    """, ("WKS02", "workstation", "HQ"))
    asset_id = cur.lastrowid

    # Insert ticket
    cur.execute("""
        INSERT INTO tickets (
            ticket_number, title, description, category, priority, status,
            requester_id, assignee_id, asset_id,
            created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "INC-10001",
        "Password expired - user can't log in",
        "User is prompted to change password, then gets kicked back to login screen.",
        "Identity",
        "P3",
        "New",
        requester_id,
        assignee_id,
        asset_id,
        now(),
        now()
    ))
    ticket_id = cur.lastrowid

    # Insert internal work note
    cur.execute("""
        INSERT INTO comments (ticket_id, author_type, author_id, body, is_internal, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        ticket_id,
        "agent",
        assignee_id,
        "Initial triage: likely password expired. Will reset password and confirm login.",
        1,
        now()
    ))

    conn.commit()
    conn.close()
    print("✅ Seeded database with sample ticket:", "INC-10001")

if __name__ == "__main__":
    main()
