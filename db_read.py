import sqlite3

DB_PATH = "helpdesk.db"

def main():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    cur.execute("""
        SELECT
            t.id,
            t.ticket_number,
            t.title,
            t.priority,
            t.status,
            u.display_name AS requester,
            a.hostname AS asset
        FROM tickets t
        JOIN users u ON t.requester_id = u.id
        LEFT JOIN assets a ON t.asset_id = a.id
        ORDER BY t.id DESC
        LIMIT 20;
    """)

    rows = cur.fetchall()
    conn.close()

    print("\n=== Tickets ===")
    for r in rows:
        print(f"{r[1]} | {r[2]} | {r[3]} | {r[4]} | requester={r[5]} | asset={r[6]}")

if __name__ == "__main__":
    main()
