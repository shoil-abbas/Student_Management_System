from db import db
def low_attendance_students(threshold=75):
    with db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT a.roll_no, s.name, a.subject_code, SUM(CASE WHEN a.status='P' THEN 1 ELSE 0 END) as present, COUNT(*) as total FROM attendance a JOIN students s ON s.roll_no=a.roll_no GROUP BY a.roll_no, a.subject_code HAVING total>0")
        rows = cur.fetchall()
    results = []
    for r in rows:
        perc = (r[3]/r[4]*100) if r[4] else None
        if perc is not None and perc < threshold:
            results.append((r[0], r[1], r[2], f"{perc:.2f}%"))
    if not results: print('No low attendance students.'); return
    for row in results: print(row)
