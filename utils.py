import os
from db import db
def pause():
    input('\nPress Enter to continue...')
def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
def log_action(user, role, action):
    with db() as conn:
        cur = conn.cursor()
        cur.execute('INSERT INTO audit_logs(user,role,action) VALUES (?,?,?)', (user, role, action))
def append_csv_row(filepath, headers, row):
    first = not os.path.exists(filepath)
    with open(filepath, 'a', newline='', encoding='utf-8') as f:
        import csv
        w = csv.writer(f)
        if first and headers:
            w.writerow(headers)
        w.writerow(row)
def password_strong(pw):
    if len(pw) < 8:
        return False
    has_digit = any(c.isdigit() for c in pw)
    has_special = any(not c.isalnum() for c in pw)
    return has_digit and has_special
