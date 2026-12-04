#!/bin/sh
# Double-click to let Roy out.
cd "$(dirname "$0")" || exit 1
if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo "Python 3 with Tk is required: https://www.python.org/downloads/"
    exit 1
fi
nohup python3 roy.py >/dev/null 2>&1 &
echo "Roy is out. You can close this window."
