from db import db
def show_recent_logs(limit=50):
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT timestamp, user, role, action FROM audit_logs ORDER BY timestamp DESC LIMIT ?', (limit,))
        rows = cur.fetchall()
    if not rows: 
        print('No logs.')
        return
    for r in rows: 
        print(f"{r[0]} | {r[1]} ({r[2]}) -> {r[3]}")
