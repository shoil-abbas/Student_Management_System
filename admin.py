from db import db
from utils import ensure_dir, append_csv_row, log_action, pause
from exporter import export_students_subjects, export_students_in_subject
from importers import bulk_import_students, bulk_import_teachers, bulk_import_enrollment
import bcrypt

def add_student_record(roll, name, course, branch, section, year, semester, batch, temp_pwd='temp123', actor='admin'):
    hashed = bcrypt.hashpw((temp_pwd or 'temp123').encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    with db() as conn:
        cur = conn.cursor()
        cur.execute('INSERT OR REPLACE INTO students(roll_no,name,course,branch,section,year,semester,batch,last_updated) VALUES (?,?,?,?,?,?,?,?,datetime("now"))',
                    (roll, name, course, branch, section, year, semester, batch))
        cur.execute('INSERT OR REPLACE INTO users(username,password,role,temp) VALUES (?,?,?,?)', (roll, hashed, 'student', 1))
    log_action(actor, 'admin', f'Added/Updated student {roll}')
    return True

def update_student_record(roll, name=None, course=None, branch=None, section=None, year=None, semester=None, batch=None, actor='admin'):
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT name,course,branch,section,year,semester,batch FROM students WHERE roll_no=?', (roll,))
        r = cur.fetchone()
        if not r: return False
        name = name or r[0]; course = course or r[1]; branch = branch or r[2]; section = section or r[3]
        year = int(year) if year else r[4]; semester = int(semester) if semester else r[5]; batch = batch or r[6]
        cur.execute('UPDATE students SET name=?,course=?,branch=?,section=?,year=?,semester=?,batch=?,last_updated=datetime("now") WHERE roll_no=?', 
                    (name,course,branch,section,year,semester,batch,roll))
    log_action(actor, 'admin', f'Updated student {roll}')
    return True

def delete_student_record(roll, actor='admin'):
    with db() as conn:
        cur = conn.cursor(); cur.execute('SELECT roll_no,name,course,branch,section,year,semester,batch FROM students WHERE roll_no=?', (roll,))
        r = cur.fetchone()
        if not r: return False
        cur.execute('INSERT INTO deleted_students(roll_no,name,course,branch,section,year,semester,batch,deleted_at) VALUES (?,?,?,?,?,?,?,?,datetime("now"))', r)
        cur.execute('DELETE FROM users WHERE username=?', (roll,))
        cur.execute('DELETE FROM student_subjects WHERE roll_no=?', (roll,))
        cur.execute('DELETE FROM enrollment WHERE roll_no=?', (roll,))
        cur.execute('DELETE FROM students WHERE roll_no=?', (roll,))
    ensure_dir('archive'); append_csv_row('archive/deleted_students.csv', ['deleted_at','roll_no','name','course','branch','section','year','semester','batch'], [None, r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]])
    log_action(actor, 'admin', f'Deleted student {roll} (archived)')
    return True

def student_add():
    roll = input('Roll No: ').strip()
    name = input('Name: ').strip()
    course = input('Course: ').strip()
    branch = input('Branch: ').strip()
    section = input('Section: ').strip().upper()
    try:
        year = int(input('Year: ').strip())
    except Exception:
        year = 0
    try:    
        semester = int(input('Semester: ').strip())
    except Exception:
        semester = 0
    batch = input('Batch: ').strip()
    temp_pwd = input('Temporary password (leave blank for temp123): ').strip() or 'temp123'
    try:
        add_student_record(roll,name,course,branch,section,year,semester,batch,temp_pwd)
        print('Student added/updated.')
    except Exception as e:
        print('Failed to add student:', e)

def student_update():
    roll = input('Roll no to update: ').strip()
    name = input('Name (leave blank to keep): ').strip()
    course = input('Course (leave blank): ').strip()
    branch = input('Branch (leave blank): ').strip()
    section = input('Section (leave blank): ').strip()
    year = input('Year (leave blank): ').strip() 
    semester = input('Semester (leave blank): ').strip()
    batch = input('Batch (leave blank): ').strip()
    try:
        ok = update_student_record(roll, name=name or None, course=course or None, branch=branch or None, section=section or None, year=year or None, semester=semester or None, batch=batch or None)
        print('Student updated.' if ok else 'Student not found.')
    except Exception as e:
        print('Failed to update:', e)


def student_delete():
    roll = input('Roll No to delete: ').strip()
    try:
        ok = delete_student_record(roll)
        print('Student deleted and archived.' if ok else 'Student not found.')
    except Exception as e:
        print('Failed to delete student:', e)


def student_search():
    key = input('Roll or name contains: ').strip()
    with db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT roll_no,name,course,branch,section,year,semester,batch FROM students WHERE roll_no=? OR name LIKE ?", (key, f"%{key}%"))
        rows = cur.fetchall()
    if not rows:
        print('No results.');
        return
    for r in rows:
        print(tuple(r))
        
        
def teacher_add():
    tid = input('Teacher ID: ').strip(); name = input('Name: ').strip(); branch = input('Branch: ').strip(); email = input('Email: ').strip()
    pwd = input('Initial temp password (leave blank for default tempteach): ').strip() or 'tempteach'
    hashed = bcrypt.hashpw(pwd.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    with db() as conn:
        cur = conn.cursor(); cur.execute('INSERT OR REPLACE INTO teachers(teacher_id,name,branch,email) VALUES (?,?,?,?)', (tid,name,branch,email))
        cur.execute('INSERT OR REPLACE INTO users(username,password,role,temp) VALUES (?,?,?,?)', (tid,hashed,'teacher',1))
    log_action('admin','admin', f'Added/Updated teacher {tid}'); print('Teacher added/updated.')
    
    
def teacher_update():
    tid = input('Teacher ID to update: ').strip()
    with db() as conn:
        cur = conn.cursor(); cur.execute('SELECT teacher_id FROM teachers WHERE teacher_id=?', (tid,))
        if not cur.fetchone(): print('Not found.'); return
        name = input('Name (leave blank): ').strip(); branch = input('Branch (leave blank): ').strip(); email = input('Email (leave blank): ').strip()
        cur.execute('SELECT name,branch,email FROM teachers WHERE teacher_id=?', (tid,)); r = cur.fetchone()
        name = name or r[0]; branch = branch or r[1]; email = email or r[2]
        cur.execute('UPDATE teachers SET name=?,branch=?,email=? WHERE teacher_id=?', (name,branch,email,tid))
    log_action('admin','admin', f'Updated teacher {tid}'); print('Teacher updated.')
    
    
def teacher_delete():
    tid = input('Teacher ID to delete: ').strip()
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT teacher_id,name,branch,email FROM teachers WHERE teacher_id=?', (tid,))
        r = cur.fetchone()
        if not r: print('Not found.'); return
        cur.execute('INSERT INTO deleted_teachers(teacher_id,name,branch,email) VALUES (?,?,?,?)', r)
        cur.execute('DELETE FROM users WHERE username=?', (tid,))
        cur.execute('UPDATE student_subjects SET teacher_id=NULL WHERE teacher_id=?', (tid,))
        cur.execute('DELETE FROM teachers WHERE teacher_id=?', (tid,))
    ensure_dir('archive'); append_csv_row('archive/deleted_teachers.csv', ['Deleted_At','Teacher ID','Name','Branch','Email'], ['now', r[0], r[1], r[2], r[3]])
    log_action('admin','admin', f'Deleted teacher {tid} (archived)'); print('Teacher deleted and archived.')
    
    
def teacher_search():
    key = input('Teacher ID or name contains: ').strip()
    with db() as conn:
        cur = conn.cursor(); cur.execute("SELECT teacher_id,name,branch,email FROM teachers WHERE teacher_id=? OR name LIKE ?", (key, f"%{key}%"))
        rows = cur.fetchall()
    if not rows:
        print('No results.')
        return
    for r in rows:
        print(tuple(r))
        
        
def subject_add():
    code = input('Subject Code: ').strip().upper(); name = input('Subject Name: ').strip(); branch = input('Branch: ').strip()
    year = input('Year (optional): ').strip(); semester = input('Semester (optional): ').strip()
    y = int(year) if year else None; s = int(semester) if semester else None
    with db() as conn:
        cur = conn.cursor(); cur.execute('INSERT OR REPLACE INTO subjects(subject_code,subject_name,branch,year,semester) VALUES (?,?,?,?,?)', (code,name,branch,y,s))
    log_action('admin','admin', f'Added/Updated subject {code}'); print('Subject added/updated.')
    
    
def subject_update():
    code = input('Subject code to update: ').strip().upper()
    with db() as conn:
        cur = conn.cursor(); cur.execute('SELECT subject_code FROM subjects WHERE subject_code=?', (code,))
        if not cur.fetchone(): print('Not found.'); return
        name = input('Subject Name (leave blank): ').strip(); branch = input('Branch (leave blank): ').strip()
        year = input('Year (leave blank): ').strip(); semester = input('Semester (leave blank): ').strip()
        cur.execute('SELECT subject_name,branch,year,semester FROM subjects WHERE subject_code=?', (code,)); r = cur.fetchone()
        name = name or r[0]; branch = branch or r[1]; year = int(year) if year else r[2]; semester = int(semester) if semester else r[3]
        cur.execute('UPDATE subjects SET subject_name=?,branch=?,year=?,semester=? WHERE subject_code=?', (name,branch,year,semester,code))
    log_action('admin','admin', f'Updated subject {code}'); print('Subject updated.')
    
    
def subject_delete():
    code = input('Subject code to delete: ').strip().upper()
    with db() as conn:
        cur = conn.cursor(); cur.execute('SELECT subject_code,subject_name FROM subjects WHERE subject_code=?', (code,))
        r = cur.fetchone(); 
        if not r: print('Not found.'); return
        cur.execute('DELETE FROM student_subjects WHERE subject_code=?', (code,))
        cur.execute('DELETE FROM subjects WHERE subject_code=?', (code,))
    log_action('admin','admin', f'Deleted subject {code}'); print('Subject deleted.')
    
    
def assign_subject_to_teacher():
    tid = input('Teacher ID: ').strip(); sub = input('Subject code: ').strip().upper(); section = input('Section: ').strip().upper()
    with db() as conn:
        cur = conn.cursor(); cur.execute('SELECT 1 FROM teachers WHERE teacher_id=?', (tid,))
        if not cur.fetchone(): print('Teacher not found.'); return
        cur.execute('SELECT branch, year, semester FROM subjects WHERE subject_code=?', (sub,))
        r = cur.fetchone()
        if not r: print('Subject not found. Add subject first.'); return
        branch, year, semester = r
        # Assign teacher to student_subjects for this subject and section, filtered by branch/year/semester
        cur.execute('UPDATE student_subjects SET teacher_id=? WHERE subject_code=? AND roll_no IN (SELECT roll_no FROM students WHERE branch=? AND year=? AND semester=? AND section=?)', (tid, sub, branch, year, semester, section))
        updated_count = cur.rowcount
        print(f'Teacher {tid} assigned to subject {sub} for section {section} ({branch} Y{year} S{semester}), {updated_count} enrollments.')
    log_action('admin','admin', f'Assigned subject {sub} to {tid} for section {section} ({branch} Y{year} S{semester})'); print('Assigned.')
    
    
def enroll_student_manual():
    roll = input('Roll No: ').strip(); subject = input('Subject Code: ').strip().upper(); teacher = input('Assign Teacher ID (leave blank to set later): ').strip() or None
    batch = input('Batch (optional): ').strip() or None; year = input('Year (optional): ').strip(); semester = input('Semester (optional): ').strip()
    y = int(year) if year else None; s = int(semester) if semester else None
    with db() as conn:
        cur = conn.cursor(); cur.execute('INSERT INTO student_subjects(roll_no,subject_code,teacher_id,batch,year,semester) VALUES (?,?,?,?,?,?)', (roll,subject,teacher,batch,y,s))
        cur.execute('INSERT OR IGNORE INTO enrollment(roll_no,subject_code) VALUES (?,?)', (roll,subject))
    log_action('admin','admin', f'Enrolled {roll} in {subject} (teacher {teacher})'); print('Enrolled.')
    
    
def enroll_batch_by_subject():
    batch = input('Batch: ').strip(); branch = input('Branch: ').strip(); year = int(input('Year: ').strip()); semester = int(input('Semester: ').strip())
    subject = input('Subject Code: ').strip().upper(); teacher = input('Assign Teacher ID (leave blank): ').strip() or None
    with db() as conn:
        cur = conn.cursor(); cur.execute('SELECT roll_no FROM students WHERE batch=? AND branch=? AND year=? AND semester=?', (batch,branch,year,semester))
        rows = cur.fetchall()
        for r in rows:
            roll = r[0]; cur.execute('INSERT OR IGNORE INTO student_subjects(roll_no,subject_code,teacher_id,batch,year,semester) VALUES (?,?,?,?,?,?)', (roll,subject,teacher,batch,year,semester))
            cur.execute('INSERT OR IGNORE INTO enrollment(roll_no,subject_code) VALUES (?,?)', (roll,subject))
    log_action('admin','admin', f'Enrolled batch {batch}/{branch}/Y{year}S{semester} into {subject}'); print('Batch enrolled.')
    
    
def import_menu():
    while True:
        print('\nImport: \n1. Students CSV \n2. Teachers CSV \n3. Enrollment CSV \n4. Back')
        c = input('Choice: ').strip()
        if c=='1': p = input('CSV path: ').strip(); bulk_import_students(p,'admin')
        elif c=='2': p = input('CSV path: ').strip(); bulk_import_teachers(p,'admin')
        elif c=='3': p = input('CSV path: ').strip(); bulk_import_enrollment(p,'admin')
        elif c=='4': break
        else: print('Invalid'); pause()
        
        
def export_menu():
    while True:
        print('\nExport: \n1. Export enrollments (all) \n2. Export enrollments by subject \n3. Back')
        c = input('Choice: ').strip()
        if c=='1': out = input('Out CSV (default students_subjects.csv): ').strip() or 'students_subjects.csv'; export_students_subjects(out)
        elif c=='2': sub = input('Subject code: ').strip().upper(); out = input('Out CSV: ').strip() or f'{sub}_students.csv'; export_students_in_subject(sub,out)
        elif c=='3': break
        else: print('Invalid'); pause()
        
        
def utilities_menu():
    while True:
        print('\nUtilities:')
        print('1. Run SQL Query')
        print('2. View Audit Logs')
        print('3. Back')
        c = input('Choice: ').strip()
        if c=='1':
            q = input('Enter SQL query: ').strip()
            if not q: continue
            with db() as conn:
                cur = conn.cursor()
                try:
                    cur.execute(q)
                    if q.lower().startswith('select'): rows = cur.fetchall(); 
                    else: print('Query executed.'); rows = None
                    log_action('admin','admin', f'Ran query: {q}')
                    if rows:
                        for r in rows: print(tuple(r))
                except Exception as e:
                    print('Error:', e)
        elif c=='2':
            from audit import show_recent_logs; show_recent_logs(); pause()
        elif c=='3': break
        else: print('Invalid'); pause()
        
        
def allot_subject_to_section(subject_code, branch, year, semester, section, actor='admin'):
    """Allot a subject to all students of given branch/year/semester/section"""
    with db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM subjects WHERE subject_code=?", (subject_code,))
        if not cur.fetchone():
            raise ValueError(f"Subject {subject_code} not found")
        cur.execute("SELECT roll_no FROM students WHERE branch=? AND year=? AND semester=? AND section=?", (branch, year, semester, section))
        rows = cur.fetchall()
        if not rows:
            raise ValueError("No students found for that section")
        count = 0
        for r in rows:
            roll = r[0] if not hasattr(r, 'keys') else r['roll_no']
            cur.execute("INSERT OR IGNORE INTO student_subjects(roll_no, subject_code, batch, year, semester) VALUES (?,?,?,?,?)", (roll, subject_code, None, year, semester))
            count += 1
    log_action(actor, 'admin', f'Allotted subject {subject_code} to section {section} ({branch} Y{year} S{semester})')
    return count

def subject_allot_to_section():
    code = input("Enter subject code: ").strip().upper()
    section = input("Section: ").strip().upper()
    with db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT branch, year, semester FROM subjects WHERE subject_code=?", (code,))
        r = cur.fetchone()
        if not r:
            print("Subject not found.")
            return
        branch, year, semester = r
        if year is None or semester is None:
            print("Subject does not have year/semester defined.")
            return
    try:
        cnt = allot_subject_to_section(code, branch, year, semester, section)
        print(f"Subject allotted to {cnt} students.")
    except Exception as e:
        print("Error:", e)


def subject_add_and_allot():
    code = input('Subject Code: ').strip().upper()
    name = input('Subject Name: ').strip()
    branch = input('Branch: ').strip()
    year = input('Year (optional): ').strip()
    semester = input('Semester (optional): ').strip()
    section = input('Section: ').strip().upper()
    y = int(year) if year else None
    s = int(semester) if semester else None
    try:
        with db() as conn:
            cur = conn.cursor()
            cur.execute('INSERT OR REPLACE INTO subjects(subject_code,subject_name,branch,year,semester) VALUES (?,?,?,?,?)', (code,name,branch,y,s))
        log_action('admin','admin', f'Added/Updated subject {code}')
        # allot subject to section
        cnt = allot_subject_to_section(code, branch, y, s, section)
        print(f'Subject added and allotted to {cnt} students.')
    except Exception as e:
        print('Failed:', e)

def full_admin_menu():
    while True:
        print('\n=== FULL ADMIN MENU ===')
        print('1. Student Management')
        print('2. Teacher Management')
        print('3. Subject Management')
        print('4. Enrollment Import / Enrollment Export')
        print('5. Utilities')
        print('6. Exit')
        c = input('Choice: ').strip()
        if c=='1':
            while True:
                print('\n-- Student Management --')
                print('1.Add Student')
                print('2.Update Student')
                print('3.Delete Student')
                print('4.Search Student')
                print('5.Import Students CSV')
                print('6.Back')
                ch = input('Choice: ').strip()
                if ch=='1': student_add()
                elif ch=='2': student_update()
                elif ch=='3': student_delete()
                elif ch=='4': student_search()
                elif ch=='5': p = input('CSV path: ').strip(); bulk_import_students(p,'admin')
                elif ch=='6': break
                else: print('Invalid'); pause()
        elif c=='2':
            while True:
                print('\n-- Teacher Management --')
                print('1.Add Teacher')
                print('2.Update Teacher')
                print('3.Delete Teacher')
                print('4.Search Teacher')
                print('5.Assign Subject')
                print('6.Import Teachers CSV')
                print('7.Back')
                ch = input('Choice: ').strip()
                if ch=='1': teacher_add()
                elif ch=='2': teacher_update()
                elif ch=='3': teacher_delete()
                elif ch=='4': teacher_search()
                elif ch=='5': assign_subject_to_teacher()
                elif ch=='6': p = input('CSV path: ').strip(); bulk_import_teachers(p,'admin')
                elif ch=='7': break
                else: print('Invalid'); pause()
        elif c=='3':
            while True:
                print('\n-- Subject Management --')
                print('1.Add Subject')
                print('2.Update Subject')
                print('3.Delete Subject')
                print('4.Assign Subject to Section')
                print('5.Back')
                ch = input('Choice: ').strip()
                if ch=='1': subject_add()
                elif ch=='2': subject_update()
                elif ch=='3': subject_delete()
                elif ch=='4': subject_add_and_allot()
                elif ch=='5': break
                else: print('Invalid'); pause()
        elif c=='4':
            while True:
                print('\n-- Enrollment --')
                print('1.Enroll Student (manual)')
                print('2.Enroll Batch')
                print('3.Bulk Import Enrollment CSV')
                print('4.Export Enrollment Data')
                print('5.Allot subject to a section')
                print('6.Back')
                ch = input('Choice: ').strip()
                if ch=='1': enroll_student_manual()
                elif ch=='2': enroll_batch_by_subject()
                elif ch=='3': import_menu()
                elif ch=='4': export_menu()
                elif ch=='5': subject_allot_to_section()
                elif ch=='6': break
                else: print('Invalid'); pause()
        elif c=='5': utilities_menu()
        elif c=='6': break
        else: print('Invalid'); pause()

if __name__ == '__main__':
    full_admin_menu()
