#!/usr/bin/env python3
import sqlite3
from contextlib import contextmanager
DB_PATH = 'sms_v8.db'

def get_connection():
    conn = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn

@contextmanager
def db():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def _ensure_subject_columns(conn):
    info = conn.execute("PRAGMA table_info(subjects)").fetchall()
    def colname(row):
        try: return row["name"]
        except Exception: return row[1]
    cols = {colname(r) for r in info}
    to_add = []
    if "branch" not in cols: to_add.append(("branch","TEXT"))
    if "year" not in cols: to_add.append(("year","INTEGER"))
    if "semester" not in cols: to_add.append(("semester","INTEGER"))
    for name, typ in to_add:
        try:
            conn.execute(f"ALTER TABLE subjects ADD COLUMN {name} {typ}")
        except Exception:
            pass

def init_db():
    """Initialize DB schema if not present."""
    with db() as conn:
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY, password TEXT NOT NULL, role TEXT NOT NULL, temp INTEGER DEFAULT 1
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS students (
            roll_no TEXT PRIMARY KEY, name TEXT, course TEXT, branch TEXT, section TEXT, year INTEGER, 
            semester INTEGER, batch TEXT, last_updated TEXT
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS teachers (
            teacher_id TEXT PRIMARY KEY, name TEXT, branch TEXT, email TEXT
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS subjects (
            subject_code TEXT PRIMARY KEY, subject_name TEXT, branch TEXT, year INTEGER, semester INTEGER
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS student_subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT, roll_no TEXT, subject_code TEXT, 
            teacher_id TEXT, batch TEXT, year INTEGER, semester INTEGER,
            FOREIGN KEY (roll_no) REFERENCES students(roll_no) ON DELETE CASCADE,
            FOREIGN KEY (subject_code) REFERENCES subjects(subject_code) ON DELETE CASCADE,
            FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id) ON DELETE SET NULL
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS enrollment (
            id INTEGER PRIMARY KEY AUTOINCREMENT, roll_no TEXT, subject_code TEXT,
            FOREIGN KEY (roll_no) REFERENCES students(roll_no) ON DELETE CASCADE,
            FOREIGN KEY (subject_code) REFERENCES subjects(subject_code) ON DELETE CASCADE
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS deleted_students (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            roll_no TEXT, name TEXT, course TEXT, branch TEXT, section TEXT, 
            year INTEGER, semester INTEGER, batch TEXT, deleted_at TEXT DEFAULT (datetime('now'))
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS deleted_teachers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, teacher_id TEXT, name TEXT, 
            branch TEXT, email TEXT, deleted_at TEXT DEFAULT (datetime('now'))
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT, roll_no TEXT NOT NULL, subject_code TEXT NOT NULL,
            date TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('P','A')),
            FOREIGN KEY (roll_no) REFERENCES students(roll_no) ON DELETE CASCADE,
            FOREIGN KEY (subject_code) REFERENCES subjects(subject_code) ON DELETE CASCADE
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, roll_no TEXT NOT NULL, subject_code TEXT NOT NULL,
            exam_type TEXT NOT NULL, marks REAL NOT NULL,
            FOREIGN KEY (roll_no) REFERENCES students(roll_no) ON DELETE CASCADE,
            FOREIGN KEY (subject_code) REFERENCES subjects(subject_code) ON DELETE CASCADE
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user TEXT, role TEXT, action TEXT, timestamp TEXT DEFAULT (datetime('now'))
        )""")
        _ensure_subject_columns(conn)
        cur.execute('SELECT 1 FROM users WHERE username=?', ('admin',))
        if not cur.fetchone():
            import bcrypt
            pwd = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            cur.execute('INSERT INTO users(username,password,role,temp) VALUES (?,?,?,?)', ('admin', pwd, 'admin', 0))

if __name__ == '__main__':
    init_db()
    print('Database initialized')
