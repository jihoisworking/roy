"""What Roy does and when. No window code here, so it can be tested."""
import math
import random
from collections import namedtuple

SLEEPING = ("sleep",)
# how long each resting activity lasts, in seconds
IDLE = {"sit": (15, 40), "wrap": (30, 90), "groom": (7, 9), "yawn": (1.5, 2), "stretch": (2.5, 3.5)}
IDLE_WEIGHTS = {"sit": 4, "wrap": 5, "groom": 2, "yawn": 1, "stretch": 0.5}
WALK_CHANCE = 0.45  # cats mostly stay put: a stroll is the rare thing
WALK_TIME = (5, 10)
NAP_TIME = (150, 360)
GRAVITY = 2000
SNAP = 40          # dropped this far under an edge, Roy still scrambles up
HOP_CHANCE = 0.25  # at the end of a window: jump down instead of turning
JUMP_CHANCE = 0.25  # after a walk or a sit: try for a higher window
MAX_RISE = 700      # how high Roy will try to jump, in pixels
MAX_REACH = 350     # and how far to the side
INSET = 20          # aim this far in from a window's corner
# a stretch of window top Roy can stand on; origin is that window's left side
Ledge = namedtuple("Ledge", "window origin left right top")


def visible_ledges(windows, screen_left, screen_right, min_top):
    """The uncovered parts of window tops. `windows` is listed front first."""
    ledges, above = [], []
    for window, left, top, right, bottom, maximized in windows:
        if not maximized and top >= min_top:
            spans = [(max(left, screen_left), min(right, screen_right))]
            for a_left, a_top, a_right, a_bottom in above:
                if a_top <= top < a_bottom:
                    spans = [piece for start, end in spans
                             for piece in ((start, min(end, a_left)), (max(start, a_right), end))]
                    spans = [(start, end) for start, end in spans if end > start]
            ledges += [Ledge(window, left, start, end, top) for start, end in spans if end > start]
        above.append((left, top, right, bottom))
    return ledges


def pick_screen(screens, x, y):
    """The (monitor, work area) pair under the point, or the nearest one."""
    def distance(screen):
        left, top, right, bottom = screen[0]
        return max(left - x, 0, x - right + 1) ** 2 + max(top - y, 0, y - bottom + 1) ** 2

    return min(screens, key=distance)


class Cat:
    def __init__(self, left, right, floor, speed, rng=None):
        self.left, self.right, self.floor, self.speed = left, right, floor, speed
        self.rng = rng or random.Random()
        self.x, self.y = (left + right) / 2, floor
        self.direction = 1
        self.ledges = []
        self.perch = None  # the Ledge underfoot, or None for the taskbar
        self.fall_speed = 0
        self.drift = 0      # sideways speed while in the air
        self.jumps = True
        self.target = None  # (ledge, x) being aimed at
        self.awake = 0
        self.awake_limit = self.rng.uniform(180, 300)
        self.enter("sit", 2)

    def enter(self, state, duration=None):
        self.state = state
        self.age = 0
        if duration is None:
            duration = self.rng.uniform(*IDLE[state])
        self.duration = duration

    @property
    def asleep(self):
        return self.state in SLEEPING

    def tick(self, dt):
        self.age += dt
        if self.state == "drag":
            return
        if self.state == "fall":
            self._fall(dt)
            return
        if not self.asleep:
            self.awake += dt
        if self.state == "walk":
            self.x += self.direction * self.speed * dt
            self._check_edge()
        if self.age >= self.duration:
            self._next()

    def _fall(self, dt):
        before = self.y
        self.x = max(self.left, min(self.right, self.x + self.drift * dt))
        self.y += self.fall_speed * dt + GRAVITY * dt * dt / 2
        self.fall_speed += GRAVITY * dt
        if self.fall_speed <= 0:  # still on the way up from a hop
            return
        under = [l for l in self.ledges if l.left <= self.x <= l.right and l.top >= before]
        landing = min(under, key=lambda l: l.top, default=None)
        ground = landing.top if landing else self.floor
        if self.y >= ground:
            self.y, self.perch = ground, landing
            self.drift = 0
            self.enter("sit", 1.5)

    def _check_edge(self):
        low, high = self.left, self.right
        if self.perch:
            low, high = max(low, self.perch.left), min(high, self.perch.right)
        if low < self.x < high:
            return
        edge = low if self.x <= low else high
        outward = self.direction
        beyond = edge + outward * 30
        if self.perch and self.left <= beyond <= self.right and self.rng.random() < HOP_CHANCE:
            self.x, self.perch = beyond, None
            self.fall_speed = -350
            self.drift = 0
            self.enter("fall", float("inf"))
        else:
            self.x = edge
            self.direction = -outward

    def set_ledges(self, ledges):
        """Take the current window tops, riding along if ours moved."""
        self.ledges = ledges
        old = self.perch
        if not old or self.state in ("drag", "fall"):
            return
        for ledge in ledges:
            x = self.x + ledge.origin - old.origin
            if ledge.window == old.window and ledge.left <= x <= ledge.right:
                self.x, self.y, self.perch = x, ledge.top, ledge
                return
        self.drop()

    def prepare_jump(self):
        """Pick a window top within reach above and start the wiggle."""
        choices = []
        for ledge in self.ledges:
            low = max(self.left, ledge.left + INSET)
            high = min(self.right, ledge.right - INSET)
            x = max(low, min(high, self.x))
            if low <= high and 20 < self.y - ledge.top <= MAX_RISE and abs(x - self.x) <= MAX_REACH:
                choices.append((ledge, x))
        if not choices:
            return False
        self.target = self.rng.choice(choices)
        self.direction = 1 if self.target[1] >= self.x else -1
        self.enter("wiggle", 1.4)
        return True

    def _leap(self):
        wanted, x = self.target
        # the window may have moved or been covered during the wiggle
        ledge = next((l for l in self.ledges
                      if l.window == wanted.window and l.left <= x <= l.right), None)
        if not ledge or not 0 < self.y - ledge.top <= MAX_RISE:
            self.enter("sit", 2)
            return
        apex = ledge.top - 60
        self.fall_speed = -math.sqrt(2 * GRAVITY * (self.y - apex))
        airtime = -self.fall_speed / GRAVITY + math.sqrt(2 * (ledge.top - apex) / GRAVITY)
        self.drift = (x - self.x) / airtime
        self.perch = None
        self.enter("fall", float("inf"))

    def _next(self):
        if self.state == "wiggle":
            self._leap()
        elif self.asleep:
            self.wake()
        elif self.state == "yawn" and self.awake >= self.awake_limit:
            self.enter(self.rng.choice(SLEEPING), self.rng.uniform(*NAP_TIME))
        elif self.awake >= self.awake_limit:
            self.enter("yawn")
        elif (self.jumps and self.state in ("walk", "sit", "wrap")
              and self.rng.random() < JUMP_CHANCE and self.prepare_jump()):
            return
        elif self.state != "walk" and self.rng.random() < WALK_CHANCE:
            self.direction = self.rng.choice((-1, 1))
            self.enter("walk", self.rng.uniform(*WALK_TIME))
        else:  # settle into a different resting pose
            poses = [pose for pose in IDLE if pose != self.state]
            self.enter(self.rng.choices(poses, weights=[IDLE_WEIGHTS[p] for p in poses])[0])

    def nap(self):
        """Put to sleep from the menu: lasts until woken."""
        self.enter(self.rng.choice(SLEEPING), float("inf"))

    def wake(self):
        self.awake = 0
        self.awake_limit = self.rng.uniform(180, 300)
        self.enter("stretch")

    def click(self):
        if self.state not in ("drag", "fall"):
            if self.asleep:
                self.awake = 0
            self.enter("purr", 2.5)

    def drag(self, x, y):
        self.x = max(self.left, min(self.right, x))
        self.y = min(self.floor, y)
        self.perch = None
        self.drift = 0
        if self.state != "drag":
            self.enter("drag", float("inf"))

    def drop(self):
        self.fall_speed = 0
        self.drift = 0
        self.perch = None
        if self.state == "drag":
            for ledge in self.ledges:
                if ledge.left <= self.x <= ledge.right and 0 <= self.y - ledge.top <= SNAP:
                    self.y, self.perch = ledge.top, ledge
                    self.enter("sit", 1.5)
                    return
        self.enter("fall", float("inf"))

    def picture(self):
        """The (pose name, frame number) to show now."""
        if self.state == "walk":
            return "walk", int(self.age * 4) % 4
        if self.asleep:
            return self.state, int(self.age / 1.2) % 2
        if self.state == "groom":
            if self.age < self.duration / 2:  # first lick the paw, then wash with it
                return "lick", int(self.age * 3) % 2
            return "wash", (0, 1, 2, 1)[int(self.age * 4) % 4]
        if self.state == "wiggle":
            return "wiggle", int(self.age * 8) % 2
        if self.state == "fall" and self.drift:
            return "walk", 0  # mid-leap, legs out
        if self.state in ("drag", "fall"):
            return "dangle", int(self.age * 3) % 2
        return self.state, 0
