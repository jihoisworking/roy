"""Start Roy for real, walk through every state, and fail on any error."""
import subprocess
import sys
import time
import tkinter as tk
import types

import roy

# another program's window, which Roy should be able to find
OTHER = (
    "import sys, tkinter as tk; r = tk.Tk(); r.title('shelf'); r.geometry('400x200+200+300');"
    "r.attributes('-topmost', sys.platform == 'win32'); r.lift(); r.after(20000, r.destroy); r.mainloop()"
)

roy.desktop.before_tk()
other = subprocess.Popen([sys.executable, "-c", OTHER])
time.sleep(4)
root = tk.Tk()
errors = []
root.report_callback_exception = lambda kind, error, trace: errors.append(repr(error))
app = roy.App(root)
cat = app.cat
print("work area", roy.desktop.work_area(root))
found = roy.desktop.windows()
print("windows found", len(found), [w[1:] for w in found])
shelf_seen = any(380 <= right - left <= 440 for _, left, top, right, bottom, _ in found)
print("other window seen", shelf_seen)


def step(states):
    if states:
        cat.enter(states[0], 5)
        app.draw()
        root.after(150, step, states[1:])
        return
    press = types.SimpleNamespace(x_root=int(cat.x), y_root=int(cat.y) - 10)
    app.on_press(press)
    app.on_motion(types.SimpleNamespace(x_root=press.x_root - 100, y_root=press.y_root - 200))
    app.on_release(press)
    root.after(2000, root.destroy)


root.after(500, step, ["walk", "sit", "wrap", "groom", "yawn", "stretch", "wiggle", "sleep", "purr"])
root.mainloop()
print("errors", errors)
other.terminate()
sys.exit(1 if errors or not shelf_seen else 0)
