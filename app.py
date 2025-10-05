from db import init_db
from auth import login_prompt
from admin import full_admin_menu
from student import student_menu_loop
from teacher import teacher_menu_loop
def main():
    init_db()
    while True:
        username, role = login_prompt()
        if role == 'admin':
            full_admin_menu()
        elif role == 'student':
            student_menu_loop(username)
        elif role == 'teacher':
            teacher_menu_loop(username)
if __name__ == '__main__':
    main()
