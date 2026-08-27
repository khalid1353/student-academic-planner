courses = []

def show_main_menu():
    print("\n===== STUDENT ACADEMIC PLANNER =====")
    print("1. Course Management")
    print("2. Task Management")
    print("3. Progress Summary")
    print("4. Exit")

def get_menu_choice():
    while True:
        try:
            choice= int(input("enter your choice!\n"))
            if 1<=choice<=4:
                return choice
            else:
                print("Please enter a number between 1 and 4")
        except ValueError:
            print("Invalid input.Please enter a number")

def show_course_menu():
    print("===== COURSE MANAGEMENT =====")
    print("1. Add Course")
    print("2. View Courses")
    print("3. Back to Main Menu")

def get_course_choice():
    while True:
        try:
            choice= int(input("enter your choice!\n"))
            if 1<=choice<=3:
                return choice
            else:
                print("Please enter a number between 1 and 3")
        except ValueError:
            print("Invalid input.Please enter a number")

def add_course():
    course_code = input("Enter your course code")
    course_name = input("Enter your course name")
    course = f"{course_code}: {course_name}"
    courses.append(course)
    print(f"{course}\nAdded course successfully.")

def view_courses():
    if courses==[]:
        print("No courses added yet.")
    else:
        print("===== YOUR COURSES =====")
        for i in range(len(courses)):
            print(f"{i+1}. {courses[i]}")

while True:
    show_main_menu()
    choice= get_menu_choice()
    if choice==1:
        while True:
            show_course_menu()
            course_choice= get_course_choice()
            if course_choice==1:
                add_course()
            elif course_choice==2:
                view_courses()
            else:
                break
    elif choice==2:
        print("\nYou selected Task Management")
    elif choice==3:
        print("\nYou selected progress summary.")
    else:
        print("Thank you for using STUDENT ACADEMIC PLANNER")
        break
