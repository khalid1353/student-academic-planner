#!/bin/zsh
# Launch Student Academic Planner with the Homebrew Python that has Tkinter.
cd "$(dirname "$0")"

PYTHON_PATH="$(brew --prefix python@3.14 2>/dev/null)/bin/python3.14"

if [[ ! -x "$PYTHON_PATH" ]]; then
    osascript -e 'display alert "Python 3.14 not found" message "Please install Homebrew Python 3.14 and python-tk@3.14 first."'
    exit 1
fi

"$PYTHON_PATH" "$(dirname "$0")/main.py"
