import csv
from db import db
from utils import log_action
import bcrypt

def hashpw(pw):
    return bcrypt.hashpw(pw.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def bulk_import_students(csv_path, admin_user='admin'):
    count = 0
    expected = {'roll_no','name','course','branch','section','year','semester','batch'}
    try:
        with open(csv_path, newline='', encoding='utf-8') as f, db() as conn:
            reader = csv.DictReader(f); cur = conn.cursor()
            if not expected.issubset(set(reader.fieldnames or [])):
                raise ValueError('CSV missing required columns')
            for row in reader:
                try:
                    cur.execute('INSERT OR REPLACE INTO students(roll_no,name,course,branch,section,year,semester,batch,last_updated) VALUES (?,?,?,?,?,?,?,?,datetime("now"))',
                            (row['roll_no'], row['name'], row['course'], row['branch'], row['section'], int(row['year']), int(row['semester']), row['batch']))
                    tmp = row.get('temp_password','temp123')
                    cur.execute('INSERT OR REPLACE INTO users(username,password,role,temp) VALUES (?,?,?,?)', (row['roll_no'], hashpw(tmp), 'student', 1))
                    count += 1
                except Exception as e:
                    print('Skipping row due to error:', e)
    except Exception as e:
        print("Invalid ",e)
    log_action(admin_user, 'admin', f'Bulk import students from {csv_path} -> {count} rows')
    print(f'Imported {count} students from {csv_path}')
    
def bulk_import_teachers(csv_path, admin_user='admin'):
    count = 0
    with open(csv_path, newline='', encoding='utf-8') as f, db() as conn:
        reader = csv.DictReader(f); cur = conn.cursor()
        for row in reader:
            try:
                cur.execute('INSERT OR REPLACE INTO teachers(teacher_id,name,branch,email) VALUES (?,?,?,?)', (row['teacher_id'], row['name'], row.get('branch'), row.get('email')))
                tmp = row.get('temp_password','tempteach')
                cur.execute('INSERT OR REPLACE INTO users(username,password,role,temp) VALUES (?,?,?,?)', (row['teacher_id'], hashpw(tmp), 'teacher', 1))
                count += 1
            except Exception as e:
                print('Skipping row due to error:', e)
    log_action(admin_user, 'admin', f'Bulk import teachers from {csv_path} -> {count} rows')
    print(f'Imported {count} teachers from {csv_path}')
    
    
def bulk_import_enrollment(csv_path, admin_user='admin'):
    count = 0
    with open(csv_path, newline='', encoding='utf-8') as f, db() as conn:
        reader = csv.DictReader(f); cur = conn.cursor()
        for row in reader:
            try:
                cur.execute('INSERT INTO student_subjects(roll_no,subject_code,teacher_id,batch,year,semester) VALUES (?,?,?,?,?,?)',
                            (row['roll_no'], row['subject_code'], row.get('teacher_id'), row.get('batch'), int(row.get('year') or 0), int(row.get('semester') or 0)))
                cur.execute('INSERT OR IGNORE INTO enrollment(roll_no,subject_code) VALUES (?,?)', (row['roll_no'], row['subject_code']))
                count += 1
            except Exception as e:
                print('Skipping row due to error:', e)
    log_action(admin_user, 'admin', f'Bulk import enrollment from {csv_path} -> {count} rows')
    print(f'Imported {count} enrollments from {csv_path}')

def bulk_import_attendance(csv_path, admin_user='admin'):
    count = 0
    expected = {'roll_no', 'subject_code', 'date', 'status'}
    try:
        with open(csv_path, newline='', encoding='utf-8') as f, db() as conn:
            reader = csv.DictReader(f)
            if not expected.issubset(set(reader.fieldnames or [])):
                raise ValueError('CSV missing required columns for attendance')
            cur = conn.cursor()
            for row in reader:
                try:
                    if row['status'] not in ('P', 'A'):
                        print(f"Skipping row with invalid status: {row}")
                        continue
                    # Check if teacher is assigned to the subject and student (only for teachers, not admin)
                    if admin_user != 'admin':
                        cur.execute('SELECT 1 FROM student_subjects WHERE roll_no=? AND subject_code=? AND teacher_id=?', (row['roll_no'], row['subject_code'], admin_user))
                        if not cur.fetchone():
                            print(f"Skipping row: Teacher {admin_user} not assigned to student {row['roll_no']} for subject {row['subject_code']}")
                            continue
                    cur.execute('INSERT OR REPLACE INTO attendance (roll_no, subject_code, date, status) VALUES (?, ?, ?, ?)',
                                (row['roll_no'], row['subject_code'], row['date'], row['status']))
                    count += 1
                except Exception as e:
                    print('Skipping row due to error:', e)
    except Exception as e:
        print("Invalid attendance CSV:", e)
    role = 'teacher' if admin_user != 'admin' else 'admin'
    log_action(admin_user, role, f'Bulk import attendance from {csv_path} -> {count} rows')
    print(f'Imported {count} attendance records from {csv_path}')

def bulk_import_marks(csv_path, admin_user='admin'):
    count = 0
    expected = {'roll_no', 'subject_code', 'exam_type', 'marks'}
    try:
        with open(csv_path, newline='', encoding='utf-8') as f, db() as conn:
            reader = csv.DictReader(f)
            if not expected.issubset(set(reader.fieldnames or [])):
                raise ValueError('CSV missing required columns for marks')
            cur = conn.cursor()
            for row in reader:
                try:
                    marks_val = float(row['marks'])
                    # Check if teacher is assigned to the subject and student (only for teachers, not admin)
                    if admin_user != 'admin':
                        cur.execute('SELECT 1 FROM student_subjects WHERE roll_no=? AND subject_code=? AND teacher_id=?', (row['roll_no'], row['subject_code'], admin_user))
                        if not cur.fetchone():
                            print(f"Skipping row: Teacher {admin_user} not assigned to student {row['roll_no']} for subject {row['subject_code']}")
                            continue
                    cur.execute('INSERT OR REPLACE INTO marks (roll_no, subject_code, exam_type, marks) VALUES (?, ?, ?, ?)',
                                (row['roll_no'], row['subject_code'], row['exam_type'], marks_val))
                    count += 1
                except Exception as e:
                    print('Skipping row due to error:', e)
    except Exception as e:
        print("Invalid marks CSV:", e)
    role = 'teacher' if admin_user != 'admin' else 'admin'
    log_action(admin_user, role, f'Bulk import marks from {csv_path} -> {count} rows')
    print(f'Imported {count} marks records from {csv_path}')
