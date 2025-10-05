import getpass, bcrypt
from db import db
from utils import log_action, password_strong
def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
def check_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False
def prompt_role():
    while True:
        print('\nLogin as:')
        print('1.Admin')
        print('2.Student')
        print('3.Teacher')
        c = input('Choice: ').strip()
        if c in ('1','2','3'):
            return 'admin' if c=='1' else ('student' if c=='2' else 'teacher')
        print('Invalid choice.')
def ensure_default_admin():
    # create default admin and a sample teacher with hashed passwords if not present
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT password FROM users WHERE username=?', ('admin',))
        if not cur.fetchone():
            cur.execute('INSERT OR REPLACE INTO users(username,password,role,temp) VALUES (?,?,?,?)', ('admin', hash_password('admin123'), 'admin', 0))
        cur.execute('SELECT password FROM users WHERE username=?', ('T001',))
        if not cur.fetchone():
            cur.execute('INSERT OR REPLACE INTO users(username,password,role,temp) VALUES (?,?,?,?)', ('T001', hash_password('teach'), 'teacher', 1))
            cur.execute('INSERT OR IGNORE INTO teachers(teacher_id,name,branch,email) VALUES (?,?,?,?)', ('T001','Rahul Verma','CSE','rahul@example.com'))
def login_prompt():
    ensure_default_admin()
    while True:
        print('\n=== Student Management System v8.4 ===')
        role = prompt_role()
        username = input('Username: ').strip()
        password = getpass.getpass('Password: ').strip()
        with db() as conn:
            cur = conn.cursor()
            cur.execute('SELECT role,password,temp FROM users WHERE username=? AND role=?', (username, role))
            row = cur.fetchone()
        if row and check_password(password, row[1]):
            if row[2] == 1:
                print('Temporary password detected — you must change it now.')
                if not change_password_first_time(username):
                    continue
            log_action(username, role, 'login')
            print(f'Login successful as {role}')
            return username, role
        else:
            print('Invalid credentials. Try again.')
def change_password_first_time(username):
    import getpass
    from db import db
    from utils import password_strong, log_action
    print('Set a new password (min 8 chars, include number and special char).')
    new = getpass.getpass('New password: ').strip()
    confirm = getpass.getpass('Confirm: ').strip()
    if new != confirm:
        print('Mismatch.'); return False
    if not password_strong(new):
        print('Password too weak. Try again.'); return False
    with db() as conn:
        cur = conn.cursor()
        cur.execute('UPDATE users SET password=?, temp=0 WHERE username=?', (hash_password(new), username))
    log_action(username, 'teacher' if username.startswith('T') else 'student', 'first_time_password_change')
    print('Password set. Please login again.')
    return True
def change_password(username):
    import getpass
    from db import db
    from utils import password_strong, log_action
    old = getpass.getpass('Old password: ').strip()
    new = getpass.getpass('New password: ').strip()
    confirm = getpass.getpass('Confirm: ').strip()
    if new != confirm:
        print('Mismatch.'); return False
    with db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT password FROM users WHERE username=?', (username,))
        row = cur.fetchone()
        if not row or not check_password(old, row[0]):
            print('Old password incorrect.'); return False
    if not password_strong(new):
        print('Password too weak.'); return False
    with db() as conn:
        cur = conn.cursor()
        cur.execute('UPDATE users SET password=?, temp=0 WHERE username=?', (hash_password(new), username))
    role = 'teacher' if username.startswith('T') else ('student' if username!='admin' else 'admin')
    log_action(username, role, 'change_password')
    print('Password changed.')
    return True
