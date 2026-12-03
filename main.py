import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager
import math

# -------------------- DATABASE --------------------

DB_FILE = Path(__file__).with_name("student_planner.db")


@contextmanager
def get_connection():
    """Open a database connection with foreign-key support and always close it."""
    connection = sqlite3.connect(DB_FILE)
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def setup_database():
    """Create the database tables if they do not already exist."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                credit REAL NOT NULL DEFAULT 3
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                course_id INTEGER,
                due_date TEXT,
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'Pending',
                description TEXT,
                FOREIGN KEY (course_id) REFERENCES courses(id)
                    ON DELETE SET NULL
            )
        """)
        connection.commit()


# -------------------- DATA FUNCTIONS --------------------

def get_all_courses():
    with get_connection() as connection:
        return connection.execute(
            "SELECT id, code, name, credit FROM courses ORDER BY code"
        ).fetchall()


def add_course_to_db(code, name, credit):
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO courses (code, name, credit) VALUES (?, ?, ?)",
            (code, name, credit)
        )
        connection.commit()


def update_course_in_db(course_id, code, name, credit):
    with get_connection() as connection:
        connection.execute(
            "UPDATE courses SET code=?, name=?, credit=? WHERE id=?",
            (code, name, credit, course_id)
        )
        connection.commit()


def delete_course_from_db(course_id):
    with get_connection() as connection:
        connection.execute("DELETE FROM courses WHERE id=?", (course_id,))
        connection.commit()


def get_all_tasks():
    with get_connection() as connection:
        return connection.execute("""
            SELECT tasks.id, tasks.title,
                   COALESCE(courses.code || ' - ' || courses.name, 'No course'),
                   tasks.due_date, tasks.priority, tasks.status,
                   COALESCE(tasks.description, '')
            FROM tasks
            LEFT JOIN courses ON tasks.course_id = courses.id
            ORDER BY
                CASE tasks.status WHEN 'Pending' THEN 0
                                  WHEN 'In Progress' THEN 1 ELSE 2 END,
                tasks.due_date
        """).fetchall()


def add_task_to_db(title, course_id, due_date, priority, status, description):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO tasks (title, course_id, due_date, priority, status, description)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, course_id, due_date, priority, status, description))


def update_task_in_db(task_id, title, course_id, due_date, priority, status, description):
    with get_connection() as connection:
        connection.execute("""
            UPDATE tasks
            SET title=?, course_id=?, due_date=?, priority=?, status=?, description=?
            WHERE id=?
        """, (title, course_id, due_date, priority, status, description, task_id))
        connection.commit()


def delete_task_from_db(task_id):
    with get_connection() as connection:
        connection.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        connection.commit()


def get_dashboard_counts():
    with get_connection() as connection:
        course_count = connection.execute(
            "SELECT COUNT(*) FROM courses"
        ).fetchone()[0]
        total_tasks = connection.execute(
            "SELECT COUNT(*) FROM tasks"
        ).fetchone()[0]
        completed = connection.execute(
            "SELECT COUNT(*) FROM tasks WHERE status='Completed'"
        ).fetchone()[0]
        pending = connection.execute(
            "SELECT COUNT(*) FROM tasks WHERE status='Pending'"
        ).fetchone()[0]
    return course_count, total_tasks, completed, pending


# -------------------- MAIN APPLICATION --------------------

class StudentAcademicPlanner:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Academic Planner")
        self.root.geometry("1100x700")
        self.root.minsize(900, 600)
        self.selected_course_id = None
        self.selected_task_id = None

        self.setup_style()
        self.build_layout()
        self.show_dashboard()

    def add_placeholder(self, entry, placeholder):
        entry.placeholder = placeholder
        entry.placeholder_active = True
        entry.insert(0, placeholder)
        entry.configure(foreground="#999999")

        def on_focus_in(_event):
            if entry.placeholder_active:
                entry.delete(0, "end")
                entry.configure(foreground="#203047")
                entry.placeholder_active = False

        def on_focus_out(_event):
            if not entry.get().strip():
                entry.delete(0, "end")
                entry.insert(0, placeholder)
                entry.configure(foreground="#999999")
                entry.placeholder_active = True

        entry.bind("<FocusIn>", on_focus_in)
        entry.bind("<FocusOut>", on_focus_out)

    def get_entry_value(self, entry):
        if entry.placeholder_active:
            return ""
        return entry.get().strip()

    def clear_placeholder_entry(self, entry):
        entry.delete(0, "end")
        entry.insert(0, entry.placeholder)
        entry.configure(foreground="#999999")
        entry.placeholder_active = True

    def set_placeholder_entry(self, entry, value):
        entry.delete(0, "end")
        if value:
            entry.insert(0, value)
            entry.configure(foreground="#203047")
            entry.placeholder_active = False
        else:
            self.clear_placeholder_entry(entry)   

    def setup_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", rowheight=28, font=("Arial", 10))
        style.configure("Treeview.Heading", font=("Arial", 10, "bold"))
        style.configure("Title.TLabel", font=("Arial", 22, "bold"))
        style.configure("Subtitle.TLabel", font=("Arial", 11))
        style.configure("Field.TLabel", font=("Arial", 10, "bold"), foreground="#203047")
        style.configure("Hint.TLabel", font=("Arial", 9), foreground="#68758a")
        style.configure("Primary.TButton", font=("Arial", 10, "bold"), padding=8)
        style.configure("Nav.TButton", font=("Arial", 11), padding=10)

    def build_layout(self):
        self.sidebar = tk.Frame(self.root, bg="#203047", width=250)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        logo = tk.Label(
            self.sidebar,
            text="STUDENT\nACADEMIC PLANNER",
            bg="#203047",
            fg="white",
            font=("Arial", 15, "bold"),
            justify="left",
            anchor="w",
            pady=28
        )
        logo.pack(fill="x", padx=12)

        nav_items = [
            ("Dashboard", self.show_dashboard),
            ("Course Management", self.show_courses),
            ("Task Management", self.show_tasks),
            ("Progress Summary", self.show_progress),
        ]
        for label, command in nav_items:
            ttk.Button(
                self.sidebar, text=label, command=command,
                style="Nav.TButton"
            ).pack(fill="x", padx=12, pady=5)

        ttk.Button(
            self.sidebar, text="Exit", command=self.exit_application,
            style="Nav.TButton"
        ).pack(side="bottom", fill="x", padx=12, pady=18)

        self.content = tk.Frame(self.root, bg="#f3f5f8")
        self.content.pack(side="right", fill="both", expand=True)

    def clear_content(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    def page_heading(self, title, subtitle=""):
        heading = tk.Frame(self.content, bg="#f3f5f8")
        heading.pack(fill="x", padx=28, pady=(24, 16))
        ttk.Label(heading, text=title, style="Title.TLabel").pack(anchor="w")
        if subtitle:
            ttk.Label(heading, text=subtitle, style="Subtitle.TLabel").pack(anchor="w", pady=(5, 0))

    def make_tree(self, parent, columns, headings, widths):
        frame = tk.Frame(parent, bg="white")
        frame.pack(fill="both", expand=True, padx=28, pady=10)
        tree = ttk.Treeview(frame, columns=columns, show="headings")
        for column, heading, width in zip(columns, headings, widths):
            tree.heading(column, text=heading)
            tree.column(column, width=width, anchor="w")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return tree

    # -------------------- DASHBOARD --------------------

    def show_dashboard(self):
        self.clear_content()
        self.page_heading("Dashboard", "Welcome to your Student Academic Planner")
        counts = get_dashboard_counts()

        cards = tk.Frame(self.content, bg="#f3f5f8")
        cards.pack(fill="x", padx=28, pady=12)
        card_info = [
            ("Total Courses", counts[0]),
            ("Total Tasks", counts[1]),
            ("Completed Tasks", counts[2]),
            ("Pending Tasks", counts[3]),
        ]
        for title, value in card_info:
            card = tk.Frame(cards, bg="white", padx=22, pady=22,
                            highlightbackground="#dce2ea", highlightthickness=1)
            card.pack(side="left", fill="both", expand=True, padx=6)
            tk.Label(card, text=str(value), bg="white", fg="#203047",
                     font=("Arial", 25, "bold")).pack(anchor="w")
            tk.Label(card, text=title, bg="white", fg="#596579",
                     font=("Arial", 10)).pack(anchor="w", pady=(5, 0))

        info = tk.Frame(self.content, bg="white", padx=24, pady=22)
        info.pack(fill="x", padx=34, pady=24)
        tk.Label(info, text="Getting started", bg="white",
                 font=("Arial", 15, "bold"), fg="#203047").pack(anchor="w")
        tk.Label(
            info,
            text=("1. Add your university courses in Course Management.\n"
                  "2. Add assignments, exams and study activities in Task Management.\n"
                  "3. Update task status as you make progress.\n"
                  "4. Check Progress Summary to review your academic workload."),
            bg="white", fg="#455166", justify="left",
            font=("Arial", 11), pady=12
        ).pack(anchor="w")

    # -------------------- COURSE MANAGEMENT --------------------

    def show_courses(self):
        self.clear_content()
        self.page_heading("Course Management", "Add, view, edit and remove your courses")

        form = tk.Frame(self.content, bg="white", padx=20, pady=16)
        form.pack(fill="x", padx=28, pady=5)

        fields = [
            ("Course Code", 0),
            ("Course Name", 1),
            ("Credit", 2),
        ]

        for label, column in fields:
            ttk.Label(form, text=label, style="Field.TLabel").grid(
                row=0, column=column, sticky="w",
                padx=(0 if column == 0 else 12, 0), pady=(0, 5)
            )

        self.course_code_entry = ttk.Entry(form, width=20)
        self.course_name_entry = ttk.Entry(form, width=34)
        self.course_credit_entry = ttk.Entry(form, width=12)

        self.add_placeholder(self.course_code_entry, "Example: CSE101")
        self.add_placeholder(
            self.course_name_entry,
            "Example: Introduction to Programming"
        )
        self.course_credit_entry.insert(0, "3")

        self.course_code_entry.grid(row=1, column=0, sticky="ew", pady=2)
        self.course_name_entry.grid(row=1, column=1, sticky="ew", padx=12, pady=2)
        self.course_credit_entry.grid(row=1, column=2, sticky="ew", padx=12, pady=2)

        buttons = tk.Frame(form, bg="white")
        buttons.grid(row=3, column=0, columnspan=3, sticky="w", pady=(14, 0))
        ttk.Button(buttons, text="Add Course", command=self.add_course,
                   style="Primary.TButton").pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="Update Selected", command=self.update_course).pack(side="left", padx=6)
        ttk.Button(buttons, text="Delete Selected", command=self.delete_course).pack(side="left", padx=6)
        ttk.Button(buttons, text="Clear", command=self.clear_course_form).pack(side="left", padx=6)

        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=2)
        form.grid_columnconfigure(2, weight=1)

        self.course_tree = self.make_tree(
            self.content, ("id", "code", "name", "credit"),
            ("ID", "Course Code", "Course Name", "Credit"),
            (60, 150, 450, 100)
        )
        self.course_tree.bind("<<TreeviewSelect>>", self.select_course)
        self.refresh_courses()

    def refresh_courses(self):
        for item in self.course_tree.get_children():
            self.course_tree.delete(item)
        for course in get_all_courses():
            self.course_tree.insert("", "end", values=course)

    def clear_course_form(self):
        self.selected_course_id = None
        self.clear_placeholder_entry(self.course_code_entry)
        self.clear_placeholder_entry(self.course_name_entry)
        self.course_credit_entry.delete(0, "end")
        self.course_credit_entry.insert(0, "3")

        for item in self.course_tree.selection():
            self.course_tree.selection_remove(item)

    def select_course(self, _event=None):
        selection = self.course_tree.selection()
        if not selection:
            return

        values = self.course_tree.item(selection[0], "values")
        self.selected_course_id = int(values[0])

        self.set_placeholder_entry(self.course_code_entry, values[1])
        self.set_placeholder_entry(self.course_name_entry, values[2])

        self.course_credit_entry.delete(0, "end")
        self.course_credit_entry.insert(0, values[3])

    def read_course_form(self):
        code = self.get_entry_value(self.course_code_entry).upper()
        name = self.get_entry_value(self.course_name_entry)
        credit_text = self.course_credit_entry.get().strip()

        if not code or not name or not credit_text:
            messagebox.showwarning(
                "Missing information",
                "Please fill in all course fields."
            )
            return None

        try:
            credit = float(credit_text)
            if not math.isfinite(credit) or credit <= 0 or credit > 10:
                raise ValueError
        except ValueError:
            messagebox.showwarning(
                "Invalid credit",
                "Credit must be a number greater than 0 and not more than 10."
            )
            return None

        return code, name, credit

    def add_course(self):
        data = self.read_course_form()
        if data is None:
            return
        try:
            add_course_to_db(*data)
            messagebox.showinfo("Success", "Course added successfully.")
            self.clear_course_form()
            self.refresh_courses()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate course", "This course code already exists.")

    def update_course(self):
        if self.selected_course_id is None:
            messagebox.showwarning("Select course", "Please select a course from the table first.")
            return
        data = self.read_course_form()
        if data is None:
            return
        try:
            update_course_in_db(self.selected_course_id, *data)
            messagebox.showinfo("Success", "Course updated successfully.")
            self.clear_course_form()
            self.refresh_courses()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate course", "Another course already uses this code.")

    def delete_course(self):
        if self.selected_course_id is None:
            messagebox.showwarning("Select course", "Please select a course from the table first.")
            return
        if messagebox.askyesno("Confirm delete", "Delete this course? Related tasks will remain without a course."):
            delete_course_from_db(self.selected_course_id)
            self.clear_course_form()
            self.refresh_courses()
            messagebox.showinfo("Deleted", "Course deleted successfully.")

    # -------------------- TASK MANAGEMENT --------------------

    def show_tasks(self):
        self.clear_content()
        self.page_heading("Task Management", "Manage assignments, exams and study activities")

        form = tk.Frame(self.content, bg="white", padx=20, pady=16)
        form.pack(fill="x", padx=28, pady=5)

        field_labels = [
            ("Task Title", 0, 0),
            ("Course", 0, 1),
            ("Due Date", 0, 2),
            ("Priority", 0, 3),
            ("Status", 2, 0),
            ("Description", 2, 1),
        ]

        for label, row, column in field_labels:
            ttk.Label(form, text=label, style="Field.TLabel").grid(
                row=row, column=column, sticky="w",
                padx=(0 if column == 0 else 8, 0), pady=(0, 5)
            )

        self.task_title_entry = ttk.Entry(form, width=25)
        self.task_course_combo = ttk.Combobox(form, width=25, state="readonly")
        self.task_date_entry = ttk.Entry(form, width=17)
        self.task_priority_combo = ttk.Combobox(
            form, values=("Low", "Medium", "High"), width=10, state="readonly"
        )
        self.task_priority_combo.set("Medium")
        self.task_status_combo = ttk.Combobox(
            form, values=("Pending", "In Progress", "Completed"),
            width=18, state="readonly"
        )
        self.task_status_combo.set("Pending")
        self.task_description_entry = ttk.Entry(form, width=60)
        self.add_placeholder(
            self.task_title_entry,
            "Example: Python Assignment"
        )
        self.add_placeholder(
            self.task_date_entry,
            "YYYY-MM-DD"
        )
        self.add_placeholder(
            self.task_description_entry,
            "Short note about this task"
        )

        widgets = [
            (self.task_title_entry, 0, 1),
            (self.task_course_combo, 1, 1),
            (self.task_date_entry, 2, 1),
            (self.task_priority_combo, 3, 1),
            (self.task_status_combo, 0, 3),
            (self.task_description_entry, 1, 3),
        ]
        for widget, column, row in widgets:
            widget.grid(row=row, column=column, sticky="ew",
                        padx=(0 if column == 0 else 8, 0), pady=2)

        buttons = tk.Frame(form, bg="white")
        buttons.grid(row=5, column=0, columnspan=4, sticky="w", pady=(14, 0))
        ttk.Button(buttons, text="Add Task", command=self.add_task,
                   style="Primary.TButton").pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="Update Selected", command=self.update_task).pack(side="left", padx=6)
        ttk.Button(buttons, text="Delete Selected", command=self.delete_task).pack(side="left", padx=6)
        ttk.Button(buttons, text="Clear", command=self.clear_task_form).pack(side="left", padx=6)
        ttk.Button(buttons, text="Refresh", command=self.refresh_tasks).pack(side="left", padx=6)

        for column, weight in enumerate((2, 2, 1, 2)):
            form.grid_columnconfigure(column, weight=weight)

        self.task_tree = self.make_tree(
            self.content,
            ("id", "title", "course", "due", "priority", "status", "description"),
            ("ID", "Task", "Course", "Due Date", "Priority", "Status", "Description"),
            (45, 170, 190, 105, 80, 105, 220)
        )
        self.task_tree.bind("<<TreeviewSelect>>", self.select_task)
        self.refresh_course_choices()
        self.refresh_tasks()

    def refresh_course_choices(self):
        self.course_lookup = {}
        labels = ["No course"]
        for course_id, code, name, _credit in get_all_courses():
            label = f"{code} - {name}"
            labels.append(label)
            self.course_lookup[label] = course_id
        self.task_course_combo["values"] = labels
        if self.task_course_combo.get() not in labels:
            self.task_course_combo.set("No course")

    def refresh_tasks(self):
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)
        for task in get_all_tasks():
            self.task_tree.insert("", "end", values=task)

    def clear_task_form(self):
        self.selected_task_id = None

        self.clear_placeholder_entry(self.task_title_entry)
        self.clear_placeholder_entry(self.task_date_entry)
        self.clear_placeholder_entry(self.task_description_entry)

        self.task_priority_combo.set("Medium")
        self.task_status_combo.set("Pending")

        self.refresh_course_choices()
        self.task_course_combo.set("No course")

        for item in self.task_tree.selection():
            self.task_tree.selection_remove(item)

    def select_task(self, _event=None):
        selection = self.task_tree.selection()
        if not selection:
            return

        values = self.task_tree.item(selection[0], "values")
        self.selected_task_id = int(values[0])

        self.set_placeholder_entry(self.task_title_entry, values[1])

        self.refresh_course_choices()
        self.task_course_combo.set(
            values[2] if values[2] in self.course_lookup else "No course"
        )

        self.set_placeholder_entry(self.task_date_entry, values[3])

        self.task_priority_combo.set(values[4])
        self.task_status_combo.set(values[5])

        self.set_placeholder_entry(
            self.task_description_entry, values[6]
        )

    def read_task_form(self):
        title = self.get_entry_value(self.task_title_entry)
        course_label = self.task_course_combo.get()
        due_date = self.get_entry_value(self.task_date_entry)
        priority = self.task_priority_combo.get()
        status = self.task_status_combo.get()
        description = self.get_entry_value(self.task_description_entry)

        if not title:
            messagebox.showwarning(
                "Missing title",
                "Please enter a task title."
            )
            return None

        if due_date:
            try:
                datetime.strptime(due_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showwarning(
                    "Invalid date",
                    "Use the date format YYYY-MM-DD, for example 2026-12-15."
                )
                return None

        course_id = self.course_lookup.get(course_label)

        return title, course_id, due_date, priority, status, description

    def add_task(self):
        data = self.read_task_form()
        if data is None:
            return
        title, course_id, due_date, priority, status, description = data
        add_task_to_db(title, course_id, due_date, priority, status, description)
        messagebox.showinfo("Success", "Task added successfully.")
        self.clear_task_form()
        self.refresh_tasks()

    def update_task(self):
        if self.selected_task_id is None:
            messagebox.showwarning("Select task", "Please select a task from the table first.")
            return
        data = self.read_task_form()
        if data is None:
            return
        update_task_in_db(self.selected_task_id, *data)
        messagebox.showinfo("Success", "Task updated successfully.")
        self.clear_task_form()
        self.refresh_tasks()

    def delete_task(self):
        if self.selected_task_id is None:
            messagebox.showwarning("Select task", "Please select a task from the table first.")
            return
        if messagebox.askyesno("Confirm delete", "Delete this task permanently?"):
            delete_task_from_db(self.selected_task_id)
            self.clear_task_form()
            self.refresh_tasks()
            messagebox.showinfo("Deleted", "Task deleted successfully.")

    # -------------------- PROGRESS SUMMARY --------------------

    def show_progress(self):
        self.clear_content()
        self.page_heading("Progress Summary", "A quick overview of your academic work")

        course_count, total_tasks, completed, pending = get_dashboard_counts()
        in_progress = total_tasks - completed - pending
        completion_rate = (completed / total_tasks * 100) if total_tasks else 0

        summary = tk.Frame(self.content, bg="white", padx=28, pady=25)
        summary.pack(fill="x", padx=28, pady=12)

        rows = [
            ("Total courses", course_count),
            ("Total tasks", total_tasks),
            ("Pending tasks", pending),
            ("In-progress tasks", in_progress),
            ("Completed tasks", completed),
            ("Completion rate", f"{completion_rate:.1f}%"),
        ]
        for index, (label, value) in enumerate(rows):
            tk.Label(summary, text=label, bg="white", fg="#455166",
                     font=("Arial", 12)).grid(row=index, column=0, sticky="w", pady=8)
            tk.Label(summary, text=str(value), bg="white", fg="#203047",
                     font=("Arial", 12, "bold")).grid(row=index, column=1, sticky="e", padx=40, pady=8)

        summary.grid_columnconfigure(0, weight=1)

        tk.Label(
            self.content,
            text="Tip: Keep task statuses updated to get an accurate progress report.",
            bg="#f3f5f8", fg="#596579", font=("Arial", 10)
        ).pack(anchor="w", padx=32, pady=10)

    def exit_application(self):
        if messagebox.askyesno("Exit", "Are you sure you want to close the Student Academic Planner?"):
            self.root.destroy()


def main():
    setup_database()
    root = tk.Tk()
    StudentAcademicPlanner(root)
    root.mainloop()


if __name__ == "__main__":
    main()
