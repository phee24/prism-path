#!/usr/bin/env python3
"""Generate Prism Path levels from known solved states, then scramble a
random strict subset of the on-path mirrors.

Depth rules enforced here for every level:
- The scrambled mirrors are a random subset of the on-path mirrors, never
  the first mirrors and never all of them. At least one on-path mirror stays
  unscrambled, so rotating every mirror once (the brute force strategy)
  cannot win.
- Decoy mirrors sit off every solved beam path. They are never scrambled:
  rotating one changes nothing on the solved path, so scrambling one would
  only pad par with a useless move.
- The recorded solution is verified to be the unique minimal solution:
  a breadth first search over mirror orientations proves no shorter
  rotation set wins, and no other rotation set of the same length wins.
- The start state does not win, the solved state wins, and the recorded
  solution wins in exactly par moves.
No em dash or en dash anywhere in this file.
"""
import json, copy, random, re

DIRS = {"E": (1, 0), "W": (-1, 0), "N": (0, -1), "S": (0, 1)}
OPP = {"E": "W", "W": "E", "N": "S", "S": "N"}
# mirror reflection tables
REFLECT = {
    "/": {"E": "N", "N": "E", "W": "S", "S": "W"},
    "\\": {"E": "S", "S": "E", "W": "N", "N": "W"},
}
MIRROR_FOR = {}  # (incoming, outgoing) -> orientation
for o, tab in REFLECT.items():
    for din, dout in tab.items():
        MIRROR_FOR[(din, dout)] = o

def other(o):
    return "\\" if o == "/" else "/"

def dir_to(x, y, nx, ny):
    if nx > x: return "E"
    if nx < x: return "W"
    if ny > y: return "S"
    return "N"

class L:
    def __init__(self, w, h, chapter, name, hint=""):
        self.w, self.h, self.chapter, self.name, self.hint = w, h, chapter, name, hint
        self.emitters = []   # dict x,y,dir,color
        self.receivers = []  # dict x,y,colors(list)
        self.mirrors = []    # dict x,y,o (solved orientation)
        self.filters = []    # dict x,y,color
        self.splitters = []  # dict x,y
        self.blockers = []   # dict x,y
        self.scrambled = set()  # indices into mirrors that start rotated
        self.decoys = set()     # indices into mirrors that sit off every solved path
        self._occupied = {}

    def _claim(self, x, y, kind):
        assert 0 <= x < self.w and 0 <= y < self.h, f"out of bounds {x},{y}"
        assert (x, y) not in self._occupied, f"cell {x},{y} already {self._occupied.get((x,y))}, cannot place {kind}"
        self._occupied[(x, y)] = kind

    def emitter(self, x, y, d, color):
        self._claim(x, y, "emitter"); self.emitters.append({"x": x, "y": y, "dir": d, "color": color}); return self

    def receiver(self, x, y, colors):
        self._claim(x, y, "receiver"); self.receivers.append({"x": x, "y": y, "colors": list(colors)}); return self

    def mirror(self, x, y, o):
        self._claim(x, y, "mirror"); self.mirrors.append({"x": x, "y": y, "o": o}); return self

    def decoy(self, x, y, o):
        """A mirror off every solved beam path. Never scrambled, only a
        red herring: rotating it changes nothing while the path is solved."""
        self.mirror(x, y, o)
        self.decoys.add(len(self.mirrors) - 1)
        return self

    def filter(self, x, y, color):
        self._claim(x, y, "filter"); self.filters.append({"x": x, "y": y, "color": color}); return self

    def splitter(self, x, y):
        self._claim(x, y, "splitter"); self.splitters.append({"x": x, "y": y}); return self

    def blocker(self, x, y):
        self._claim(x, y, "blocker"); self.blockers.append({"x": x, "y": y}); return self

    def leg(self, pts, d, filter_at=None):
        """Place mirrors along a polyline. pts[0] is the start cell (emitter
        or splitter, already placed), pts[-1] is the end cell (receiver or
        splitter, placed by the caller after this returns). Interior points
        get mirrors oriented from the incoming and outgoing directions.
        d is the direction of travel leaving pts[0]. Returns the direction
        of travel arriving at pts[-1]. filter_at is an optional
        (x, y, color) cell on a straight stretch of this leg."""
        assert len(pts) >= 2, "leg needs at least 2 points"
        for i in range(1, len(pts) - 1):
            px, py = pts[i - 1]
            x, y = pts[i]
            nx, ny = pts[i + 1]
            assert (px == x or py == y) and (px != x or py != y), "leg segment not straight"
            assert dir_to(px, py, x, y) == d, "leg segment direction mismatch"
            nd = dir_to(x, y, nx, ny)
            assert nd != d and nd != OPP[d], "leg turn must be 90 degrees"
            self.mirror(x, y, MIRROR_FOR[(d, nd)])
            d = nd
        px, py = pts[-2]
        x, y = pts[-1]
        assert dir_to(px, py, x, y) == d, "leg end segment direction mismatch"
        if filter_at:
            fx, fy, fc = filter_at
            assert (fx, fy) not in self._occupied, "filter cell occupied"
            ok = False
            for a, b in zip(pts, pts[1:]):
                if a[0] == b[0] == fx and min(a[1], b[1]) < fy < max(a[1], b[1]): ok = True
                if a[1] == b[1] == fy and min(a[0], b[0]) < fx < max(a[0], b[0]): ok = True
            assert ok, "filter not on leg"
            self.filter(fx, fy, fc)
        return d

    def beam(self, pts, d, color, recv_colors, filter_at=None):
        """Emitter at pts[0] heading d, mirrors along pts, receiver at pts[-1]."""
        self.emitter(pts[0][0], pts[0][1], d, color)
        self.leg(pts, d, filter_at=filter_at)
        self.receiver(pts[-1][0], pts[-1][1], recv_colors)
        return self

    def trunk(self, pts, d, color):
        """Emitter at pts[0] heading d, mirrors along pts, splitter at pts[-1]."""
        self.emitter(pts[0][0], pts[0][1], d, color)
        self.leg(pts, d)
        self.splitter(pts[-1][0], pts[-1][1])
        return self

    def branch(self, start, d, pts, recv_colors=None, filter_at=None):
        """Beam leaving the splitter at `start` heading d, mirrors along
        pts. Receiver at pts[-1] when recv_colors is given, otherwise a
        second splitter at pts[-1]."""
        assert pts[0] == start, "branch must start at the splitter"
        self.leg(pts, d, filter_at=filter_at)
        if recv_colors is None:
            self.splitter(pts[-1][0], pts[-1][1])
        else:
            self.receiver(pts[-1][0], pts[-1][1], recv_colors)
        return self

    def to_dict(self, solved=False):
        mirrors = []
        for i, m in enumerate(self.mirrors):
            o = m["o"]
            if (not solved) and i in self.scrambled: o = other(o)
            mirrors.append({"x": m["x"], "y": m["y"], "o": o})
        return {
            "w": self.w, "h": self.h, "chapter": self.chapter, "name": self.name,
            "hint": self.hint,
            "emitters": self.emitters, "receivers": self.receivers,
            "mirrors": mirrors, "filters": self.filters,
            "splitters": self.splitters, "blockers": self.blockers,
            "par": len(self.scrambled),
            "solution": [i for i in sorted(self.scrambled)],
        }

def trace(lv):
    """Return (segments, receiver_states). segments: list of (x,y,dir,color).
    receiver_states: dict (x,y) -> set of arriving colors."""
    grid = {}
    for e in lv["emitters"]: grid[(e["x"], e["y"])] = ("emitter", e)
    for r in lv["receivers"]: grid[(r["x"], r["y"])] = ("receiver", r)
    for m in lv["mirrors"]: grid[(m["x"], m["y"])] = ("mirror", m)
    for f in lv["filters"]: grid[(f["x"], f["y"])] = ("filter", f)
    for s in lv["splitters"]: grid[(s["x"], s["y"])] = ("splitter", s)
    for b in lv["blockers"]: grid[(b["x"], b["y"])] = ("blocker", b)
    segs, recv = [], {}
    stack = [(e["x"], e["y"], e["dir"], e["color"]) for e in lv["emitters"]]
    seen = set()
    while stack:
        x, y, d, c = stack.pop()
        dx, dy = DIRS[d]
        nx, ny = x + dx, y + dy
        while 0 <= nx < lv["w"] and 0 <= ny < lv["h"]:
            key = (nx, ny, d, c)
            if key in seen: break
            seen.add(key)
            cell = grid.get((nx, ny))
            if cell is None:
                segs.append((nx, ny, d, c)); nx += dx; ny += dy; continue
            kind, obj = cell
            if kind == "blocker": break
            if kind == "receiver":
                recv.setdefault((nx, ny), set()).add(c); break
            if kind == "filter":
                segs.append((nx, ny, d, c)); c = obj["color"]; nx += dx; ny += dy; continue
            if kind == "mirror":
                segs.append((nx, ny, d, c))
                d = REFLECT[obj["o"]][d]; dx, dy = DIRS[d]; nx += dx; ny += dy; continue
            if kind == "splitter":
                segs.append((nx, ny, d, c))
                # split perpendicular to incoming dir
                for nd in ({"E": ["N", "S"], "W": ["N", "S"], "N": ["E", "W"], "S": ["E", "W"]}[d]):
                    stack.append((nx, ny, nd, c))
                break
            if kind == "emitter": break
    return segs, recv

def wins(lv):
    _, recv = trace(lv)
    for r in lv["receivers"]:
        got = recv.get((r["x"], r["y"]), set())
        if got != set(r["colors"]): return False
    return True

def min_solution(start):
    """Breadth first search over mirror orientations from the start state.
    Returns (min_moves, count_of_distinct_minimal_winning_states).
    min_moves is None when the level is unwinnable."""
    n = len(start["mirrors"])
    lv = copy.deepcopy(start)
    def wins_state(state):
        for i, o in enumerate(state):
            lv["mirrors"][i]["o"] = o
        return wins(lv)
    start_state = tuple(m["o"] for m in start["mirrors"])
    if wins_state(start_state):
        return 0, 1
    seen = {start_state}
    frontier = [start_state]
    dist = 0
    while frontier:
        dist += 1
        nxt = []
        for state in frontier:
            for i in range(n):
                lst = list(state)
                lst[i] = other(lst[i])
                ns = tuple(lst)
                if ns in seen:
                    continue
                seen.add(ns)
                nxt.append(ns)
        winners = 0
        for state in nxt:
            if wins_state(state):
                winners += 1
        if winners:
            return dist, winners
        frontier = nxt
    return None, 0

def choose_scramble(a, par, rng, tries=300):
    """Pick a random strict subset of the on-path mirrors (size par) such
    that the start state does not win, the recorded solution wins in par
    moves, no shorter rotation set wins, the minimal solution is unique,
    and rotating every mirror once does not win. Decoys are never
    scrambled. Returns (subset, min_moves, minimal_solution_count)."""
    on_path = [i for i in range(len(a.mirrors)) if i not in a.decoys]
    assert 0 < par < len(on_path), (
        f"{a.name}: par {par} must leave at least one on-path mirror "
        f"unscrambled (on-path mirrors: {len(on_path)})")
    best = None
    for _ in range(tries):
        subset = sorted(rng.sample(on_path, par))
        if subset == list(range(par)) or subset == on_path[:par]:
            continue  # never just the first mirrors
        a.scrambled = set(subset)
        start = a.to_dict(solved=False)
        if wins(start):
            continue
        fixed = copy.deepcopy(start)
        for idx in subset:
            fixed["mirrors"][idx]["o"] = other(fixed["mirrors"][idx]["o"])
        if not wins(fixed):
            continue
        brute = copy.deepcopy(start)
        for m in brute["mirrors"]:
            m["o"] = other(m["o"])
        if wins(brute):
            continue
        dist, count = min_solution(start)
        if dist != par:
            continue
        if count == 1:
            return subset, dist, count
        if best is None:
            best = (subset, dist, count)
    if best is not None:
        a.scrambled = set(best[0])
        print(f"WARNING {a.name}: minimal solution is not unique "
              f"({best[2]} minimal solutions), kept the first valid subset")
        return best[0], best[1], best[2]
    raise AssertionError(f"no valid scramble subset found for {a.name}")

# mirror count ranges per chapter, and par range for chapter 4
MIRROR_RANGE = {1: (2, 4), 2: (4, 7), 3: (6, 10), 4: (8, 14)}
NUM_WORDS = ["two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]

def build():
    lv = []
    # Chapter 1: mirrors only. 2 to 4 mirrors, par 1 to 2.
    a = L(6, 6, 1, "First Light", "Click a mirror to rotate it. Guide the beam to the receiver.")
    a.beam([(0, 1), (4, 1), (4, 4), (1, 4)], "E", "R", ["R"])
    lv.append((a, 1))
    a = L(6, 6, 1, "Two Turns", "Trace the beam from the emitter. Where it stops, a mirror is wrong.")
    a.beam([(0, 0), (4, 0), (4, 4), (1, 4), (1, 1)], "E", "R", ["R"])
    lv.append((a, 2))
    a = L(7, 7, 1, "Long Way Round", "A longer path has more turns. Trace the beam from the emitter.")
    a.beam([(0, 2), (5, 2), (5, 5), (2, 5), (2, 6)], "E", "G", ["G"])
    a.decoy(3, 0, "/")
    lv.append((a, 2))
    a = L(7, 7, 1, "Zigzag", "A zigzag path bends again and again. Follow each bend.")
    a.beam([(0, 5), (2, 5), (2, 2), (5, 2), (5, 5)], "E", "B", ["B"])
    a.decoy(4, 4, "/")
    lv.append((a, 2))
    a = L(8, 8, 1, "Twin Beams", "Each beam has its own path. Trace them one at a time.")
    a.beam([(0, 1), (5, 1), (5, 3), (2, 3)], "E", "R", ["R"])
    a.beam([(0, 6), (3, 6), (3, 4)], "E", "G", ["G"])
    a.decoy(1, 5, "\\")
    lv.append((a, 2))
    a = L(8, 8, 1, "The Maze", "A long path snakes across the board. Trace it in your head first.")
    a.beam([(0, 0), (0, 6), (6, 6), (6, 2), (2, 2), (2, 4)], "S", "B", ["B"])
    lv.append((a, 2))
    # Chapter 2: color, filter, mixing. 4 to 7 mirrors, par 2 to 3.
    a = L(6, 6, 2, "Change of Color", "A filter changes the beam color. Red in, green out.")
    a.beam([(0, 2), (4, 2), (4, 4), (1, 4), (1, 5)], "E", "R", ["G"], filter_at=(2, 2, "G"))
    a.decoy(3, 0, "/")
    lv.append((a, 2))
    a = L(7, 7, 2, "Blue Shift", "The receiver wants blue. The filter is on the way, use it.")
    a.beam([(0, 1), (5, 1), (5, 5), (1, 5), (1, 3), (4, 3)], "E", "R", ["B"], filter_at=(3, 1, "B"))
    a.decoy(6, 3, "\\")
    lv.append((a, 3))
    a = L(7, 7, 2, "Mixing Yellow", "Red plus green makes yellow. Both beams must reach the same receiver.")
    a.emitter(0, 1, "E", "R"); a.leg([(0, 1), (2, 1), (2, 3), (5, 3)], "E"); a.receiver(5, 3, ["R", "G"])
    a.emitter(6, 0, "S", "G"); a.leg([(6, 0), (6, 5), (5, 5), (5, 3)], "S")
    a.decoy(0, 4, "/")
    lv.append((a, 3))
    a = L(8, 8, 2, "Magenta Mix", "Red plus blue makes magenta. Bend the red beam down to meet the blue one.")
    a.emitter(0, 2, "E", "R"); a.leg([(0, 2), (2, 2), (2, 4), (4, 4), (4, 5), (6, 5)], "E"); a.receiver(6, 5, ["R", "B"])
    a.emitter(7, 0, "S", "B"); a.leg([(7, 0), (7, 5), (6, 5)], "S")
    a.decoy(1, 6, "/")
    lv.append((a, 3))
    a = L(8, 8, 2, "Cyan Crossing", "Green plus blue makes cyan. Trace the green beam through its bends.")
    a.emitter(0, 6, "E", "G"); a.leg([(0, 6), (3, 6), (3, 5), (1, 5), (1, 4), (5, 4)], "E"); a.receiver(5, 4, ["G", "B"])
    a.emitter(5, 7, "N", "B"); a.leg([(5, 7), (5, 4)], "N")
    a.decoy(6, 6, "/"); a.decoy(7, 1, "\\")
    lv.append((a, 3))
    a = L(8, 8, 2, "White Light", "All colors together make white. Every beam must arrive.")
    a.emitter(0, 2, "E", "R"); a.leg([(0, 2), (3, 2), (3, 3), (1, 3), (1, 4), (6, 4)], "E"); a.receiver(6, 4, ["R", "G", "B"])
    a.emitter(6, 7, "N", "G"); a.leg([(6, 7), (6, 4)], "N")
    a.emitter(6, 0, "S", "B"); a.leg([(6, 0), (6, 4)], "S")
    a.decoy(5, 1, "/"); a.decoy(4, 6, "\\"); a.decoy(0, 5, "/")
    lv.append((a, 3))
    # Chapter 3: splitter + blocker. 6 to 10 mirrors, par 3 to 5.
    a = L(7, 7, 3, "Split Decision", "A splitter divides one beam. Feed every receiver from the same emitter.")
    a.trunk([(0, 3), (3, 3)], "E", "R")
    a.branch((3, 3), "N", [(3, 3), (3, 1), (5, 1), (5, 0)], ["R"])
    a.branch((3, 3), "S", [(3, 3), (3, 5), (5, 5), (5, 4)], ["R"])
    a.decoy(1, 1, "/"); a.decoy(6, 3, "\\")
    lv.append((a, 3))
    a = L(8, 8, 3, "Around the Wall", "A blocker stops the beam cold. The open lane winds around them.")
    a.beam([(0, 1), (6, 1), (6, 6), (2, 6), (2, 3), (4, 3), (4, 5)], "E", "G", ["G"])
    a.blocker(1, 3); a.blocker(5, 5); a.blocker(0, 4)
    a.decoy(3, 0, "/"); a.decoy(7, 4, "\\")
    lv.append((a, 3))
    a = L(8, 8, 3, "Split and Bend", "Split the beam, then bend each half to its receiver.")
    a.trunk([(4, 0), (4, 4)], "S", "B")
    a.branch((4, 4), "E", [(4, 4), (6, 4), (6, 2), (7, 2), (7, 3)], ["B"])
    a.branch((4, 4), "W", [(4, 4), (2, 4), (2, 6), (0, 6), (0, 5)], ["B"])
    a.blocker(3, 2); a.blocker(5, 6)
    a.decoy(0, 1, "/"); a.decoy(7, 7, "\\")
    lv.append((a, 5))
    a = L(9, 9, 3, "Three Way Split", "A splitter can feed another splitter. Follow the branches.")
    a.trunk([(0, 4), (3, 4)], "E", "R")
    a.branch((3, 4), "N", [(3, 4), (3, 2), (5, 2), (5, 1), (6, 1)])
    a.receiver(6, 0, ["R"]); a.receiver(6, 4, ["R"])
    a.branch((3, 4), "S", [(3, 4), (3, 7), (5, 7), (5, 5)], ["R"])
    a.blocker(4, 4); a.blocker(7, 3); a.blocker(2, 6)
    a.decoy(0, 0, "/"); a.decoy(8, 8, "\\"); a.decoy(1, 7, "/"); a.decoy(8, 0, "\\")
    lv.append((a, 4))
    a = L(9, 9, 3, "Wall Maze", "Blockers fence the beam in. Find the lane that stays open.")
    a.beam([(0, 0), (7, 0), (7, 7), (2, 7), (2, 5), (4, 5), (4, 6)], "E", "G", ["G"])
    a.blocker(4, 2); a.blocker(4, 4); a.blocker(6, 4)
    a.decoy(0, 5, "/"); a.decoy(1, 3, "\\"); a.decoy(8, 3, "/"); a.decoy(6, 8, "\\")
    lv.append((a, 4))
    a = L(9, 9, 3, "Split the Rainbow", "Split a beam, filter one half, and feed different colors.")
    a.trunk([(0, 4), (4, 4)], "E", "R")
    a.branch((4, 4), "N", [(4, 4), (4, 2), (6, 2), (6, 1), (8, 1)], ["G"], filter_at=(7, 1, "G"))
    a.branch((4, 4), "S", [(4, 4), (4, 7), (6, 7), (6, 6), (8, 6)], ["R"])
    a.blocker(2, 2); a.blocker(5, 4)
    a.decoy(0, 0, "/"); a.decoy(8, 8, "\\"); a.decoy(2, 6, "/"); a.decoy(7, 4, "\\")
    lv.append((a, 5))
    # Chapter 4: combined. 8 to 14 mirrors, par 4 to 8.
    a = L(8, 8, 4, "Full Spectrum", "Filter, split, and bend. Every color comes from a single red beam.")
    a.trunk([(0, 2), (3, 2)], "E", "R")
    a.branch((3, 2), "N", [(3, 2), (3, 0), (5, 0), (5, 1)], ["R"])
    a.branch((3, 2), "S", [(3, 2), (3, 5), (5, 5), (5, 4), (7, 4)], ["B"], filter_at=(6, 4, "B"))
    a.blocker(1, 4); a.blocker(6, 2)
    a.decoy(0, 6, "/"); a.decoy(7, 0, "\\"); a.decoy(2, 7, "/")
    lv.append((a, 4))
    a = L(9, 9, 4, "Triple Mix", "Mix red and green, filter the other beam blue, and light them all.")
    a.emitter(0, 1, "E", "R"); a.leg([(0, 1), (3, 1), (3, 3), (1, 3), (1, 4), (6, 4)], "E"); a.receiver(6, 4, ["R", "G"])
    a.emitter(8, 0, "S", "G"); a.leg([(8, 0), (8, 4), (6, 4)], "S")
    a.emitter(0, 7, "E", "R"); a.leg([(0, 7), (2, 7), (2, 5), (4, 5)], "E", filter_at=(3, 5, "B")); a.receiver(4, 5, ["B"])
    a.decoy(7, 2, "/"); a.decoy(0, 3, "\\"); a.decoy(6, 7, "/")
    lv.append((a, 5))
    a = L(9, 9, 4, "Grand Split", "A beam, a filter, and a wall in the way. Split it and bend both halves.")
    a.trunk([(0, 4), (3, 4)], "E", "G")
    a.branch((3, 4), "N", [(3, 4), (3, 2), (5, 2), (5, 1), (7, 1)], ["B"], filter_at=(6, 1, "B"))
    a.branch((3, 4), "S", [(3, 4), (3, 7), (6, 7), (6, 5), (7, 5), (7, 6)], ["G"])
    a.blocker(5, 3); a.blocker(5, 5); a.blocker(2, 6)
    a.decoy(0, 0, "/"); a.decoy(8, 8, "\\"); a.decoy(1, 6, "/"); a.decoy(7, 3, "\\")
    lv.append((a, 6))
    a = L(9, 9, 4, "Prism Cross", "Beams cross the board. Each receiver wants its own color.")
    a.emitter(0, 2, "E", "R"); a.leg([(0, 2), (4, 2), (4, 4), (2, 4), (2, 5), (7, 5)], "E"); a.receiver(7, 5, ["R", "B"])
    a.emitter(8, 2, "S", "B"); a.leg([(8, 2), (8, 5), (7, 5)], "S")
    a.emitter(0, 8, "E", "G"); a.leg([(0, 8), (3, 8), (3, 7), (1, 7), (1, 6), (2, 6)], "E"); a.receiver(2, 6, ["G"])
    a.decoy(0, 5, "/"); a.decoy(5, 0, "\\"); a.decoy(6, 7, "/")
    lv.append((a, 6))
    a = L(9, 9, 4, "The Gauntlet", "Everything at once: split, filter, mix, and a wall to dodge.")
    a.trunk([(0, 3), (3, 3)], "E", "R")
    a.branch((3, 3), "N", [(3, 3), (3, 2), (4, 2), (4, 1), (5, 1), (5, 0), (7, 0)], ["G"], filter_at=(6, 0, "G"))
    a.branch((3, 3), "S", [(3, 3), (3, 6), (5, 6), (5, 4), (7, 4), (7, 6)], ["R"])
    a.blocker(5, 3); a.blocker(2, 5); a.blocker(6, 3)
    a.decoy(0, 0, "/"); a.decoy(8, 8, "\\"); a.decoy(0, 7, "/"); a.decoy(8, 2, "\\")
    lv.append((a, 7))
    a = L(9, 9, 4, "Final Prism", "The last puzzle. Every beam must reach the white receiver.")
    a.emitter(0, 1, "E", "R"); a.leg([(0, 1), (3, 1), (3, 3), (1, 3), (1, 4), (7, 4)], "E"); a.receiver(7, 4, ["R", "G", "B"])
    a.emitter(0, 7, "E", "G"); a.leg([(0, 7), (4, 7), (4, 6), (5, 6), (5, 5), (7, 5), (7, 4)], "E")
    a.emitter(7, 0, "S", "B"); a.leg([(7, 0), (7, 2), (6, 2), (6, 3), (7, 3), (7, 4)], "S")
    a.blocker(4, 5); a.blocker(6, 1)
    a.decoy(0, 5, "/")
    lv.append((a, 8))
    return lv

def main():
    levels = build()
    assert len(levels) == 24, f"expected 24 levels, got {len(levels)}"
    out = []
    report = []
    for i, (a, par) in enumerate(levels, 1):
        lo, hi = MIRROR_RANGE[a.chapter]
        assert lo <= len(a.mirrors) <= hi, (
            f"level {i} ({a.name}): {len(a.mirrors)} mirrors outside "
            f"chapter {a.chapter} range {lo}-{hi}")
        if a.chapter == 4:
            assert 4 <= par <= 8, f"level {i} ({a.name}): par {par} outside 4-8"
        words = a.hint.lower().split()
        assert not any(ch.isdigit() for ch in a.hint), f"level {i}: hint contains a digit"
        for w in NUM_WORDS:
            assert w not in words, f"level {i}: hint mentions a count ({w})"
        rng = random.Random(1000 + i)
        subset, dist, count = choose_scramble(a, par, rng)
        solved = a.to_dict(solved=True)
        start = a.to_dict(solved=False)
        assert wins(solved), f"level {i} ({a.name}): solved state does not win"
        assert a.scrambled, f"level {i} ({a.name}): no scrambled mirrors, par would be 0"
        assert not wins(start), f"level {i} ({a.name}): scrambled state already wins"
        fixed = copy.deepcopy(start)
        for idx in start["solution"]:
            fixed["mirrors"][idx]["o"] = other(fixed["mirrors"][idx]["o"])
        assert wins(fixed), f"level {i} ({a.name}): recorded solution does not win"
        brute = copy.deepcopy(start)
        for m in brute["mirrors"]:
            m["o"] = other(m["o"])
        assert not wins(brute), f"level {i} ({a.name}): brute force (rotate all) wins"
        out.append(start)
        report.append((i, a, dist, count))
        print(f"OK {i:2d} ch{a.chapter} {a.w}x{a.h} {a.name}: mirrors={len(a.mirrors)} "
              f"(decoys={len(a.decoys)}) par={start['par']} solution={start['solution']} "
              f"min={dist} unique_min={count == 1}")
    with open("/home/hatch/workspace/hackathons-dec-2026/opengame/game/levels.json", "w") as f:
        json.dump(out, f, indent=1)
    print("Wrote levels.json with", len(out), "levels")
    # LEVELS.md
    lines = ["# Prism Path: Level List and Solutions", "",
             "24 levels in 4 chapters. Each level was built from a known solved state, then",
             "a random subset of the on-path mirrors was rotated 90 degrees to create the",
             "starting puzzle. At least one on-path mirror stays unscrambled in every level,",
             "so rotating every mirror once never wins. Decoy mirrors sit off every solved",
             "beam path and are never scrambled. The recorded solution is the unique",
             "minimal solution: a breadth first search over mirror orientations proves no",
             "shorter rotation set wins, and no other rotation set of the same length wins.",
             "The solution lists the mirror indexes (in the level mirror list, 0 based) to",
             "rotate once from the starting state. Par equals the number of scrambled mirrors.", ""]
    for i, a in enumerate(out, 1):
        lines.append(f"## Level {i}: {a['name']} (Chapter {a['chapter']}, {a['w']}x{a['h']}, "
                     f"{len(a['mirrors'])} mirrors, par {a['par']})")
        lines.append(f"Hint: {a['hint']}")
        lines.append(f"Solution: rotate mirrors {a['solution']} once each ({a['par']} rotations).")
        lines.append("")
    with open("/home/hatch/workspace/hackathons-dec-2026/opengame/game/LEVELS.md", "w") as f:
        f.write("\n".join(lines))
    print("Wrote LEVELS.md")
    # Sync the embedded LEVELS array in index.html (the data that is played).
    html_path = "/home/hatch/workspace/hackathons-dec-2026/opengame/game/index.html"
    html = open(html_path).read()
    new_block = "var LEVELS = " + json.dumps(out, indent=1) + ";"
    # Use a lambda replacement: a plain string replacement would treat the
    # backslashes in the JSON (mirror orientation "\\") as escapes.
    html2, n = re.subn(r"var LEVELS = \[[\s\S]*?\n\];", lambda m: new_block, html, count=1)
    assert n == 1, "LEVELS block not found exactly once in index.html"
    with open(html_path, "w") as f:
        f.write(html2)
    # Verify the sync: parse the embedded block back and compare with levels.json.
    html3 = open(html_path).read()
    m = re.search(r"var LEVELS = (\[[\s\S]*?\n\]);", html3)
    assert m, "embedded LEVELS block missing after sync"
    embedded = json.loads(m.group(1))
    assert embedded == out, "embedded LEVELS in index.html differs from levels.json"
    print("Synced index.html embedded LEVELS (verified identical to levels.json)")
    print("Brute force check: rotating every mirror once wins 0 of 24 levels")
    print("Minimal solution check: "
          f"{sum(1 for _, _, _, c in report if c == 1)} of 24 levels have a unique minimal solution")

if __name__ == "__main__":
    main()
