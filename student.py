from db import db
from utils import pause, log_action
def my_subjects(username):
    with db() as conn:
        cur = conn.cursor(); cur.execute('SELECT ss.subject_code, sub.subject_name, t.name as teacher_name FROM student_subjects ss JOIN subjects sub ON sub.subject_code=ss.subject_code JOIN teachers t ON t.teacher_id=ss.teacher_id WHERE ss.roll_no=?', (username,))
        rows = cur.fetchall()
    if not rows: print('No subjects enrolled yet.'); return
    for r in rows: print(f"{r[0]} | {r[1]} | Teacher: {r[2]}")
def student_menu_loop(username):
    while True:
        print('\n--- Student Menu ---'); print('1.My Subjects \n2.Check Attendance \n3.Check Marks \n4.Export Report Card \n5.Change Password \n6.Logout')
        c = input('Choice: ').strip()
        if c=='1': my_subjects(username)
        elif c=='2':
            with db() as conn:
                cur = conn.cursor(); cur.execute('SELECT subject_code, SUM(CASE WHEN status="P" THEN 1 ELSE 0 END) as present, COUNT(*) as total FROM attendance WHERE roll_no=? GROUP BY subject_code', (username,))
                rows = cur.fetchall()
            if not rows: print('No attendance records.'); continue
            for r in rows:
                perc = (r[1]/r[2]*100) if r[2] else 0; flag = ' **LOW ATTENDANCE**' if perc < 75 else ''
                print(f"{r[0]} | Present: {r[1]} / {r[2]} | {perc:.2f}%{flag}")
        elif c=='3':
            with db() as conn:
                cur = conn.cursor(); cur.execute('SELECT subject_code, exam_type, marks FROM marks WHERE roll_no=? ORDER BY subject_code, exam_type', (username,))
                rows = cur.fetchall()
            if not rows: print('No marks records.'); continue
            for r in rows: print(f"{r[0]} | {r[1]} | {r[2]}")
        elif c=='4':
            out = input('Output filename (e.g., rep_101.csv): ').strip() or f'rep_{username}.csv'
            from exporter import export_student_subjects
            export_student_subjects(username, out)
        elif c=='5':
            from auth import change_password
            change_password(username)
        elif c=='6': break
        else: print('Invalid'); pause()
