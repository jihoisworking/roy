import random
import unittest

from behavior import Cat, Ledge, pick_screen, visible_ledges
from sprites import frames, runs


def make(seed=1):
    return Cat(left=0, right=800, floor=600, speed=60, rng=random.Random(seed))


def run(cat, seconds, step=0.05):
    seen = []
    for _ in range(int(seconds / step)):
        cat.tick(step)
        if not seen or seen[-1] != cat.state:
            seen.append(cat.state)
    return seen


class CatTest(unittest.TestCase):
    def test_stays_on_the_floor_and_inside_the_screen(self):
        cat = make()
        for _ in range(20000):
            cat.tick(0.05)
            self.assertTrue(0 <= cat.x <= 800)
            self.assertEqual(cat.y, 600)

    def test_turns_around_at_the_edge(self):
        cat = make()
        cat.enter("walk", 10)
        cat.x, cat.direction = 799, 1
        cat.tick(0.1)
        self.assertEqual((cat.x, cat.direction), (800, -1))

    def test_every_state_has_a_picture(self):
        poses = frames()
        cat = make()
        for _ in range(40000):
            cat.tick(0.05)
            name, index = cat.picture()
            self.assertLess(index, len(poses[name]))

    def test_grooming_licks_the_paw_then_washes_the_face(self):
        cat = make()
        cat.enter("groom", 8)
        shown = []
        for _ in range(150):
            cat.tick(0.05)
            name = cat.picture()[0]
            if not shown or shown[-1] != name:
                shown.append(name)
        self.assertEqual(shown, ["lick", "wash"])

    def test_mostly_stays_put(self):
        cat = make()
        walking = 0
        for _ in range(72000):  # one hour
            cat.tick(0.05)
            walking += cat.state == "walk"
        self.assertTrue(0 < walking / 72000 < 0.1, walking / 72000)

    def test_gets_sleepy_then_wakes_with_a_stretch(self):
        cat = make()
        seen = run(cat, 900)
        nap = next(i for i, s in enumerate(seen) if s == "sleep")
        self.assertEqual(seen[nap - 1], "yawn")
        self.assertEqual(seen[nap + 1], "stretch")

    def test_click_purrs_then_goes_back_to_normal(self):
        cat = make()
        cat.click()
        self.assertEqual(cat.state, "purr")
        run(cat, 5)
        self.assertNotEqual(cat.state, "purr")

    def test_dragged_and_dropped_cat_falls_to_the_floor(self):
        cat = make()
        cat.drag(300, 100)
        run(cat, 3)
        self.assertEqual((cat.state, cat.x, cat.y), ("drag", 300, 100))
        cat.drop()
        self.assertEqual(cat.state, "fall")
        run(cat, 2)
        self.assertEqual(cat.y, 600)
        self.assertNotEqual(cat.state, "fall")

    def test_cannot_be_dragged_off_screen(self):
        cat = make()
        cat.drag(-50, 9999)
        self.assertEqual((cat.x, cat.y), (0, 600))

    def test_sent_to_sleep_stays_asleep_until_woken(self):
        cat = make()
        cat.nap()
        run(cat, 1200)
        self.assertTrue(cat.asleep)
        cat.wake()
        self.assertEqual(cat.state, "stretch")


# a window whose top edge is at y=300, from x=200 to x=500
SHELF = Ledge(window=1, origin=200, left=200, right=500, top=300)


def perched():
    cat = make()
    cat.set_ledges([SHELF])
    cat.drag(350, 150)
    cat.drop()
    run(cat, 1)
    return cat


class LedgeTest(unittest.TestCase):
    def test_lands_on_a_window_below(self):
        cat = perched()
        self.assertEqual((cat.y, cat.perch), (300, SHELF))

    def test_dropped_just_under_the_edge_still_climbs_on(self):
        cat = make()
        cat.set_ledges([SHELF])
        cat.drag(350, 320)
        cat.drop()
        self.assertEqual((cat.y, cat.perch), (300, SHELF))

    def test_dropped_beside_the_window_falls_to_the_floor(self):
        cat = make()
        cat.set_ledges([SHELF])
        cat.drag(600, 150)
        cat.drop()
        run(cat, 2)
        self.assertEqual((cat.y, cat.perch), (600, None))

    def test_moves_along_with_the_window(self):
        cat = perched()
        cat.set_ledges([Ledge(1, 260, 260, 560, 250)])
        self.assertEqual((cat.x, cat.y), (410, 250))

    def test_falls_when_the_window_goes_away(self):
        cat = perched()
        cat.set_ledges([])
        self.assertEqual(cat.state, "fall")
        run(cat, 2)
        self.assertEqual(cat.y, 600)

    def test_sleeping_cat_stays_on_the_window(self):
        cat = perched()
        cat.nap()
        run(cat, 5)
        self.assertEqual((cat.y, cat.asleep), (300, True))

    def test_walking_turns_back_or_hops_off_at_the_edge(self):
        outcomes = set()
        for seed in range(40):
            cat = make(seed)
            cat.set_ledges([SHELF])
            cat.drag(350, 300)
            cat.drop()
            cat.enter("walk", 10)
            cat.x, cat.direction = 499, 1
            cat.tick(0.1)
            if cat.state == "walk":
                self.assertEqual((cat.x, cat.direction), (500, -1))
                outcomes.add("turn")
            else:
                run(cat, 2)
                self.assertEqual((cat.y, cat.perch), (600, None))
                outcomes.add("hop")
        self.assertEqual(outcomes, {"turn", "hop"})


class JumpTest(unittest.TestCase):
    def ready(self, ledge=SHELF, x=150):
        cat = make()
        cat.set_ledges([ledge])
        cat.x = x
        return cat

    def test_wiggles_first_then_lands_on_the_window_above(self):
        cat = self.ready()
        self.assertTrue(cat.prepare_jump())
        self.assertEqual((cat.state, cat.direction), ("wiggle", 1))
        seen = []
        while cat.perch is None and len(seen) < 200:
            cat.tick(0.05)
            seen.append(cat.state)
        self.assertIn("fall", seen)
        self.assertEqual((cat.y, cat.perch), (300, SHELF))
        self.assertTrue(200 <= cat.x <= 500)

    def test_does_not_try_what_is_too_high_or_too_far(self):
        self.assertFalse(self.ready(Ledge(1, 200, 200, 500, -200)).prepare_jump())
        self.assertFalse(self.ready(x=790, ledge=Ledge(1, 0, 0, 100, 300)).prepare_jump())

    def test_gives_up_if_the_window_vanishes_while_wiggling(self):
        cat = self.ready()
        cat.prepare_jump()
        cat.set_ledges([])
        run(cat, 3)
        self.assertEqual((cat.y, cat.perch), (600, None))

    def test_jumps_on_its_own_sometimes_unless_switched_off(self):
        for enabled in (True, False):
            cat = make()
            cat.jumps = enabled
            cat.awake_limit = float("inf")
            cat.set_ledges([Ledge(1, 0, 0, 800, 300)])
            self.assertEqual("wiggle" in run(cat, 1800), enabled)


class ScreenTest(unittest.TestCase):
    # (monitor rectangle, work area), primary first
    MAIN = ((0, 0, 1920, 1080), (0, 0, 1920, 1032))
    LEFT = ((-1280, 100, 0, 1124), (-1280, 100, 0, 1084))

    def test_picks_the_monitor_under_the_point(self):
        both = [self.MAIN, self.LEFT]
        self.assertEqual(pick_screen(both, 500, 500), self.MAIN)
        self.assertEqual(pick_screen(both, -500, 500), self.LEFT)

    def test_picks_the_nearest_one_for_a_point_between_screens(self):
        self.assertEqual(pick_screen([self.MAIN, self.LEFT], -60, 80), self.LEFT)   # 20 below vs 60 aside
        self.assertEqual(pick_screen([self.MAIN, self.LEFT], 5000, 500), self.MAIN)


class RunsTest(unittest.TestCase):
    def test_runs_cover_exactly_the_opaque_pixels(self):
        for grids in frames().values():
            for grid in grids:
                painted = [["."] * len(row) for row in grid]
                for x, y, length, key in runs(grid):
                    painted[y][x:x + length] = [key] * length
                self.assertEqual(painted, grid)


class VisibleLedgeTest(unittest.TestCase):
    # (window, left, top, right, bottom, maximized), front window first
    def test_front_window_hides_part_of_the_one_behind(self):
        front, back = (1, 300, 100, 400, 500, False), (2, 200, 300, 600, 700, False)
        spans = [(l.window, l.left, l.right) for l in visible_ledges([front, back], 0, 800, 50)]
        self.assertEqual(spans, [(1, 300, 400), (2, 200, 300), (2, 400, 600)])

    def test_maximized_window_is_not_a_ledge_but_hides_others(self):
        big, back = (1, 0, 0, 800, 600, True), (2, 200, 300, 500, 500, False)
        self.assertEqual(visible_ledges([big, back], 0, 800, 50), [])

    def test_no_ledge_without_headroom_and_clipped_to_the_screen(self):
        high, wide = (1, 100, 20, 200, 60, False), (2, -100, 300, 900, 500, False)
        spans = [(l.window, l.left, l.right) for l in visible_ledges([high, wide], 0, 800, 50)]
        self.assertEqual(spans, [(2, 0, 800)])


if __name__ == "__main__":
    unittest.main()
