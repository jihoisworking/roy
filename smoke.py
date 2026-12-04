"""Start Roy for real, walk through every state, and fail on any error."""
import sys
import tkinter as tk
import types

import roy

root = tk.Tk() if roy.desktop.before_tk() is None else None
errors = []
root.report_callback_exception = lambda kind, error, trace: errors.append(repr(error))
app = roy.App(root)
cat = app.cat
print("work area", roy.desktop.work_area(root))
print("windows found", len(roy.desktop.windows()))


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
sys.exit(1 if errors or cat.y != cat.floor else 0)
