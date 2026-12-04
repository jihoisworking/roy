"""Roy, a small pixel cat who lives on your desktop."""
import sys
import time
import tkinter as tk
from pathlib import Path

from behavior import Cat, pick_screen, visible_ledges
from sprites import PALETTE, SIZE, WIDTH, frames, runs

if sys.platform == "darwin":
    import macos as desktop
elif sys.platform == "win32":
    import windows as desktop
else:
    sys.exit("Roy can only live on Windows or macOS.")

HEADROOM = 10      # extra rows above the cat for hearts
SIZES = {"Small": 4, "Medium": 6, "Large": 9}  # screen pixels per 3 art pixels
DEFAULT_SIZE = SIZES["Medium"]
SIZE_FILE = Path.home() / ".roy_size"
NO_JUMP_FILE = Path.home() / ".roy_no_jump"  # exists when jumping is switched off
HEART = ["01010", "11111", "11111", "01110", "00100"]


def load_size():
    try:
        size = int(SIZE_FILE.read_text())
    except (OSError, ValueError):
        return DEFAULT_SIZE
    return size if size in SIZES.values() else DEFAULT_SIZE


def save_size(size):
    try:
        SIZE_FILE.write_text(str(size))
    except OSError:
        pass  # Roy still changes size, it just is not remembered


class App:
    def __init__(self, root):
        self.root = root
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        clear = desktop.make_transparent(root)
        root.config(bg=clear)

        self.canvas = tk.Canvas(root, bg=clear, highlightthickness=0)
        self.canvas.pack()
        self.sprite = self.canvas.create_image(0, 0, anchor="nw")

        self.screens = desktop.screens()
        self.screen = self.screens[0]
        left, self.top, right, bottom = self.screen[1]
        # cat.x is the middle of the window, cat.y its bottom edge
        self.cat = Cat(left, right, bottom, speed=0)
        self.scans = 0
        self.size = tk.IntVar(value=load_size())
        self.cat.jumps = not NO_JUMP_FILE.exists()
        self.jumps = tk.BooleanVar(value=self.cat.jumps)
        self.resize()

        self.press = None
        self.dragging = False
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_motion)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        for event in desktop.MENU_EVENTS:
            self.canvas.bind(event, self.on_menu)

        self.last = time.monotonic()
        self.draw()
        self.loop()
        self.watch_windows()

    def resize(self):
        """Redraw everything at the chosen size."""
        dpi = desktop.ui_scale(self.root)
        self.thirds = max(3, round(self.size.get() * dpi))
        self.scale = self.thirds / 3
        self.width = round(WIDTH * self.scale)
        self.height = round((SIZE + HEADROOM) * self.scale)
        self.canvas.config(width=self.width, height=self.height)
        self.canvas.coords(self.sprite, 0, self.height - round(SIZE * self.scale))
        grids = {(name, i, side): grid if side == 1 else [r[::-1] for r in grid]
                 for name, grid_list in frames().items()
                 for i, grid in enumerate(grid_list)
                 for side in (1, -1)}
        if desktop.IMAGES_SHOW:
            self.images = {key: self._image(grid) for key, grid in grids.items()}
        else:
            self.runs = {key: runs(grid) for key, grid in grids.items()}
        self.shown = None  # forces the rectangles to be redrawn
        self.cat.speed = 10 * self.scale  # an unhurried stroll
        self.use_screen(self.screen)

    def use_screen(self, screen):
        """Keep Roy within this screen's work area."""
        self.screen = screen
        left, self.top, right, bottom = screen[1]
        cat = self.cat
        cat.left, cat.right, cat.floor = left + self.width // 2, right - self.width // 2, bottom
        cat.x = max(cat.left, min(cat.right, cat.x))

    def check_screens(self):
        """Follow monitors being plugged in, pulled out or rearranged."""
        screens = desktop.screens()
        if not screens or screens == self.screens:
            return
        self.screens = screens
        # same monitor if it is still there, otherwise back to the primary one
        screen = next((s for s in screens if s[0] == self.screen[0]), screens[0])
        self.use_screen(screen)
        if not self.dragging:
            self.cat.perch, self.cat.y = None, self.cat.floor
            self.cat.enter("sit", 2)

    def change_size(self):
        save_size(self.size.get())
        self.resize()
        self.draw()

    def change_jumps(self):
        self.cat.jumps = self.jumps.get()
        try:
            if self.cat.jumps:
                NO_JUMP_FILE.unlink(missing_ok=True)
            else:
                NO_JUMP_FILE.touch()
        except OSError:
            pass  # still applies until Roy goes home

    def _image(self, grid):
        image = tk.PhotoImage(width=WIDTH, height=SIZE)
        for y, row in enumerate(grid):
            for x, key in enumerate(row):
                if key != ".":
                    image.put(PALETTE[key], (x, y))
        return image.zoom(self.thirds).subsample(3)

    def loop(self):
        now = time.monotonic()
        # cap the step so Roy does not teleport after the PC wakes up
        self.cat.tick(min(now - self.last, 0.2))
        self.last = now
        self.draw()
        self.root.after(50, self.loop)

    def watch_windows(self):
        self.scans += 1
        if self.scans % 20 == 0:  # every couple of seconds
            self.check_screens()
        self.watch_once()
        self.root.after(100, self.watch_windows)

    def watch_once(self):
        """Keep track of the window tops Roy can sit on."""
        left, _, right, bottom = self.screen[1]
        headroom = self.top + round(SIZE * self.scale)
        ledges = visible_ledges(desktop.windows(), left, right, headroom)
        self.cat.set_ledges([ledge for ledge in ledges if ledge.top < bottom])

    def draw(self):
        cat = self.cat
        name, index = cat.picture()
        side = cat.direction if name in ("walk", "wiggle") else 1
        if desktop.IMAGES_SHOW:
            self.canvas.itemconfig(self.sprite, image=self.images[name, index, side])
        elif self.shown != (name, index, side):
            self.shown = (name, index, side)
            self._paint(self.runs[self.shown])
        self.canvas.delete("heart")
        if cat.state == "purr":
            rise = cat.age * 4
            for column, delay in ((7, 0), (33, 3), (21, 6)):
                if rise > delay:
                    self._heart(column, HEADROOM + 4 - (rise - delay))
        x = int(cat.x - self.width / 2)
        y = max(self.top, int(cat.y - self.height))
        self.root.geometry(f"{self.width}x{self.height}+{x}+{y}")

    def _paint(self, strips):
        """Draw the pose out of rectangles, where images do not show."""
        s, top = self.scale, self.height - round(SIZE * self.scale)
        self.canvas.delete("cat")
        for x, y, length, key in strips:
            self.canvas.create_rectangle(round(x * s), top + round(y * s),
                                         round((x + length) * s), top + round((y + 1) * s),
                                         fill=PALETTE[key], width=0, tags="cat")

    def _heart(self, column, row):
        s = self.scale
        for j, line in enumerate(HEART):
            for i, on in enumerate(line):
                if on == "1" and row + j >= 0:
                    x, y = (column + i) * s, int((row + j) * s)
                    self.canvas.create_rectangle(x, y, x + s, y + s, fill="#ff6b81",
                                                 width=0, tags="heart")

    def on_press(self, event):
        self.press = (event.x_root, event.y_root,
                      event.x_root - self.cat.x, event.y_root - self.cat.y)
        self.dragging = False

    def on_motion(self, event):
        if not self.press:
            return
        start_x, start_y, off_x, off_y = self.press
        if abs(event.x_root - start_x) + abs(event.y_root - start_y) > 5:
            self.dragging = True
        if self.dragging:
            screen = pick_screen(self.screens, event.x_root, event.y_root)
            if screen != self.screen:
                self.use_screen(screen)
                self.watch_once()
            self.cat.drag(event.x_root - off_x, event.y_root - off_y)
            self.draw()

    def on_release(self, event):
        if self.press:
            if self.dragging:
                self.cat.drop()
            else:
                self.cat.click()
        self.press = None

    def on_menu(self, event):
        menu = tk.Menu(self.root, tearoff=False)
        if self.cat.asleep:
            menu.add_command(label="Wake up", command=self.cat.wake)
        else:
            menu.add_command(label="Take a nap", command=self.cat.nap)
        sizes = tk.Menu(menu, tearoff=False)
        for label, value in SIZES.items():
            sizes.add_radiobutton(label=label, value=value, variable=self.size,
                                  command=self.change_size)
        menu.add_cascade(label="Size", menu=sizes)
        menu.add_checkbutton(label="Jump onto windows", variable=self.jumps, command=self.change_jumps)
        menu.add_separator()
        menu.add_command(label="Send home (quit)", command=self.root.destroy)
        menu.tk_popup(event.x_root, event.y_root)


def main():
    if desktop.already_running():
        return
    desktop.before_tk()
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
