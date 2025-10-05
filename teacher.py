from db import db
from utils import pause, log_action, ensure_dir
from importers import bulk_import_attendance, bulk_import_marks
import datetime
def teacher_menu_loop(username):
    while True:
        print('\n--- Teacher Menu ---'); print('1.View My Subjects \n2.Add Attendance \n3.Add/Update Marks \n4.Export My Students \n5.Bulk Import Attendance \n6.Bulk Import Marks \n7.Logout')
        c = input('Choice: ').strip()
        if c == '1':
            with db() as conn:
                cur = conn.cursor(); cur.execute('SELECT DISTINCT ss.subject_code, sub.subject_name FROM student_subjects ss JOIN subjects sub ON sub.subject_code=ss.subject_code WHERE ss.teacher_id=?', (username,))
                subs = cur.fetchall()
            if not subs: print('No assigned subjects.')
            else:
                for s in subs: print(f"{s[0]} | {s[1]}")
        elif c == '2':
            add_attendance(username)
        elif c == '3':
            add_marks(username)
        elif c == '4':
            sub = input('Subject code to export students: ').strip().upper(); out = input('Output CSV (default): ').strip() or f'{sub}_students.csv'
            from exporter import export_students_in_subject; export_students_in_subject(sub,out)
        elif c == '5':
            p = input('CSV path for bulk attendance: ').strip(); bulk_import_attendance(p, username)
        elif c == '6':
            p = input('CSV path for bulk marks: ').strip(); bulk_import_marks(p, username)
        elif c == '7': break
        else: print('Invalid'); pause()

def add_attendance(username):
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT DISTINCT ss.subject_code, sub.subject_name FROM student_subjects ss JOIN subjects sub ON sub.subject_code=ss.subject_code WHERE ss.teacher_id=?', (username,))
        subs = cur.fetchall()
    if not subs:
        print('No subjects assigned.'); pause(); return
    print('Your subjects:')
    for s in subs: print(f"{s[0]} | {s[1]}")
    sub = input('Enter subject code: ').strip().upper()
    if sub not in [s[0] for s in subs]:
        print('Invalid subject code.'); pause(); return
    section = input('Enter section: ').strip().upper()
    date_str = input('Enter date (YYYY-MM-DD): ').strip()
    try:
        datetime.datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        print('Invalid date format.'); pause(); return
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT ss.roll_no, s.name FROM student_subjects ss JOIN students s ON s.roll_no=ss.roll_no WHERE ss.subject_code=? AND ss.teacher_id=? AND s.section=? ORDER BY ss.roll_no ASC', (sub, username, section))
        students = cur.fetchall()
    if not students:
        print('No students in this subject and section.'); pause(); return
    print(f'Adding attendance for {sub} section {section} on {date_str}:')
    for roll, name in students:
        status = input(f'{roll} {name} (P/A) [P]: ').strip().upper() or 'P'
        if status not in ('P', 'A'):
            status = 'P'
        with db() as conn:
            cur = conn.cursor()
            cur.execute('INSERT OR REPLACE INTO attendance (roll_no, subject_code, date, status) VALUES (?, ?, ?, ?)', (roll, sub, date_str, status))
    log_action(username, 'teacher', f'add_attendance_{sub}_{section}_{date_str}')
    print('Attendance added.'); pause()

def add_marks(username):
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT DISTINCT ss.subject_code, sub.subject_name FROM student_subjects ss JOIN subjects sub ON sub.subject_code=ss.subject_code WHERE ss.teacher_id=?', (username,))
        subs = cur.fetchall()
    if not subs:
        print('No subjects assigned.'); pause(); return
    print('Your subjects:')
    for s in subs: print(f"{s[0]} | {s[1]}")
    sub = input('Enter subject code: ').strip().upper()
    if sub not in [s[0] for s in subs]:
        print('Invalid subject code.'); pause(); return
    section = input('Enter section: ').strip().upper()
    exam_type = input('Enter exam type (e.g., Midterm, Final): ').strip()
    if not exam_type:
        print('Exam type required.'); pause(); return
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT ss.roll_no, s.name FROM student_subjects ss JOIN students s ON s.roll_no=ss.roll_no WHERE ss.subject_code=? AND ss.teacher_id=? AND s.section=? ORDER BY ss.roll_no ASC', (sub, username, section))
        students = cur.fetchall()
    if not students:
        print('No students in this subject and section.'); pause(); return
    print(f'Adding/updating marks for {sub} section {section} - {exam_type}:')
    for roll, name in students:
        marks_str = input(f'{roll} {name} marks: ').strip()
        try:
            marks = float(marks_str)
        except ValueError:
            print('Invalid marks, skipping.'); continue
        with db() as conn:
            cur = conn.cursor()
            cur.execute('INSERT OR REPLACE INTO marks (roll_no, subject_code, exam_type, marks) VALUES (?, ?, ?, ?)', (roll, sub, exam_type, marks))
    log_action(username, 'teacher', f'add_marks_{sub}_{section}_{exam_type}')
    print('Marks added/updated.'); pause()
