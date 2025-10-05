Student Management System v8.4 - Full Admin Menu + Password Hashing (bcrypt)

What's new in v8.4:
- Full hierarchical Admin menu (Student / Teacher / Subject / Enrollment / Utilities)
- Password hashing using bcrypt (install dependency below)
- All previous features retained: attendance, marks, enrollment, exports, imports, audit logs.

Requirements:
- Python 3.8+
- Install bcrypt: pip install bcrypt

Run:
1. pip install bcrypt
2. python3 app.py
Default admin credentials (on first run):
  username: admin
  password: admin123
Example teacher (temp): T001 / tempteach  (first login forces change)

Sample CSVs available in sample_csvs/ for quick import.

- New: Bulk subject allotment to a whole section via Admin → Enrollment → option 6.
- New: Bulk import attendance and marks from CSV files via Admin → Enrollment → Import → options 4 and 5.
  - Attendance CSV format: roll_no, subject_code, date, status (P/A)
  - Marks CSV format: roll_no, subject_code, exam_type, marks
  - Sample CSVs available in sample_csvs/ for quick testing.
