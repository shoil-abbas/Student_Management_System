import csv, os
from db import db
from utils import ensure_dir
def export_students_subjects(out_csv='students_subjects.csv'):
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT ss.roll_no, s.name, ss.subject_code, sub.subject_name, ss.teacher_id, ss.batch, ss.year, ss.semester FROM student_subjects ss JOIN students s ON s.roll_no=ss.roll_no JOIN subjects sub ON sub.subject_code=ss.subject_code ORDER BY ss.roll_no')
        rows = cur.fetchall()
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['Roll No','Student Name','Subject Code','Subject Name','Teacher ID','Batch','Year','Semester'])
        for r in rows: w.writerow(r)
    print('Exported students subjects ->', out_csv)
def export_students_in_subject(subject_code, out_csv):
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT ss.roll_no, s.name, ss.teacher_id FROM student_subjects ss JOIN students s ON s.roll_no=ss.roll_no WHERE ss.subject_code=?', (subject_code,))
        rows = cur.fetchall()
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['Roll No','Student Name','Teacher ID'])
        for r in rows: w.writerow(r)
    print('Exported ->', out_csv)

def export_student_subjects(username, out_csv):
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT DISTINCT ss.subject_code, sub.subject_name, COALESCE(t.name, "Not Assigned") as teacher_name, ss.batch FROM student_subjects ss JOIN subjects sub ON sub.subject_code=ss.subject_code LEFT JOIN teachers t ON t.teacher_id=ss.teacher_id WHERE ss.roll_no=?', (username,))
        rows = cur.fetchall()
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['Subject Code','Subject Name','Teacher Name','Batch'])
        for r in rows: w.writerow(r)
    print('Exported student subjects ->', out_csv)
