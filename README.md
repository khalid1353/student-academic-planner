# Student Academic Planner

A desktop GUI Student Academic Planner built with Python Tkinter and SQLite.

## Features
- Dashboard with course and task counts
- Course Management: add, view, update, delete
- Task Management: add, view, update, delete
- Task fields: course, due date, priority, status, description
- Progress Summary with pending, in-progress, completed tasks and completion rate
- SQLite database persistence
- Input validation and clear field labels/help text

## Requirements
- macOS
- Homebrew
- Python 3.14 and Tkinter support

Install the required Python components once:

```bash
brew install python@3.14 python-tk@3.14
```

## Run
Double-click **Run Student Academic Planner.command**.

If macOS blocks the first launch, right-click the file, choose **Open**, then confirm. You can also run it from Terminal:

```bash
"$(brew --prefix python@3.14)/bin/python3.14" main.py
```

## Database
The `student_planner.db` file is created automatically beside `main.py`. It stores courses and tasks. Do not delete it unless you intentionally want to erase the saved data.

## Notes
- Due dates are optional. If provided, use `YYYY-MM-DD`, e.g. `2026-12-15`.
- Course codes must be unique.
- Credit must be greater than 0 and no more than 10.
- Deleting a course keeps its tasks and changes their course reference to `No course`.
