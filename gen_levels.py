#!/usr/bin/env python3
"""Generate Prism Path levels from known solved states, then scramble mirrors.
Every level is verified: solved state wins, scrambled state is solvable by
rotating the scrambled mirrors back, and the recorded solution wins.
No em dash or en dash anywhere in this file.
"""
import json, copy

DIRS = {"E": (1, 0), "W": (-1, 0), "N": (0, -1), "S": (0, 1)}
# mirror reflection tables
REFLECT = {
    "/": {"E": "N", "N": "E", "W": "S", "S": "W"},
    "\\": {"E": "S", "S": "E", "W": "N", "N": "W"},
}
MIRROR_FOR = {}  # (incoming, outgoing) -> orientation
for o, tab in REFLECT.items():
    for din, dout in tab.items():
        MIRROR_FOR[(din, dout)] = o

COLORS = {"R": "red", "G": "green", "B": "blue"}

def other(o):
    return "\\" if o == "/" else "/"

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
        self._occupied = {}

    def _claim(self, x, y, kind):
        assert 0 <= x < self.w and 0 <= y < self.h, f"out of bounds {x},{y}"
        assert (x, y) not in self._occupied, f"cell {x},{y} already {self._occupied.get((x,y))}, cannot place {kind}"
        self._occupied[(x, y)] = kind

    def emitter(self, x, y, d, color):
        self._claim(x, y, "emitter"); self.emitters.append({"x": x, "y": y, "dir": d, "color": color}); return self

    def receiver(self, x, y, colors):
        self._claim(x, y, "receiver"); self.receivers.append({"x": x, "y": y, "colors": list(colors)}); return self

    def mirror(self, x, y, o, scramble=False):
        self._claim(x, y, "mirror"); self.mirrors.append({"x": x, "y": y, "o": o})
        if scramble: self.scrambled.add(len(self.mirrors) - 1)
        return self

    def filter(self, x, y, color):
        self._claim(x, y, "filter"); self.filters.append({"x": x, "y": y, "color": color}); return self

    def splitter(self, x, y):
        self._claim(x, y, "splitter"); self.splitters.append({"x": x, "y": y}); return self

    def blocker(self, x, y):
        self._claim(x, y, "blocker"); self.blockers.append({"x": x, "y": y}); return self

    def path(self, ex, ey, ed, color, turns, rx, ry, rcolors, filter_at=None):
        """One beam path: emitter at (ex,ey) heading ed, mirrors at each turn
        point in `turns` (list of (x,y)), receiver at (rx,ry) needing rcolors.
        filter_at: optional (x,y,color) cell on a straight stretch."""
        self.emitter(ex, ey, ed, color)
        pts = [(ex, ey)] + list(turns) + [(rx, ry)]
        d = ed
        for i in range(1, len(pts) - 1):
            x, y = pts[i]
            nx, ny = pts[i + 1]
            nd = "E" if nx > x else ("W" if nx < x else ("S" if ny > y else "N"))
            assert nd != d or True
            # straight check: segment from prev point to this point must be axis aligned
            px, py = pts[i - 1]
            assert px == x or py == y, "path segment not straight"
            assert nx == x or ny == y, "path segment not straight"
            o = MIRROR_FOR[(d, nd)]
            self.mirror(x, y, o, scramble=False)
            d = nd
        if filter_at:
            fx, fy, fc = filter_at
            # filter must lie on a straight stretch of this path, not on a mirror/emitter/receiver
            assert (fx, fy) not in self._occupied, "filter cell occupied"
            # check collinear with some segment
            ok = False
            for a, b in zip(pts, pts[1:]):
                if a[0] == b[0] == fx and min(a[1], b[1]) < fy < max(a[1], b[1]): ok = True
                if a[1] == b[1] == fy and min(a[0], b[0]) < fx < max(a[0], b[0]): ok = True
            assert ok, "filter not on path"
            self.filter(fx, fy, fc)
        self.receiver(rx, ry, rcolors)
        return self

    def scramble(self, indices):
        for i in indices: self.scrambled.add(i)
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

def build():
    lv = []
    # Chapter 1: mirrors only
    a = L(6, 6, 1, "First Light", "Click a mirror to rotate it. Guide the beam to the receiver.")
    a.path(0, 1, "E", "R", [(3, 1)], 3, 4, ["R"]); a.scramble([0]); lv.append(a)
    a = L(6, 6, 1, "Two Turns", "One beam, two mirrors. Rotate each mirror once to complete the path.")
    a.path(0, 0, "E", "R", [(4, 0), (4, 4)], 1, 4, ["R"]); a.scramble([0, 1]); lv.append(a)
    a = L(7, 7, 1, "Long Way Round", "The beam must travel around the board. Follow the corners.")
    a.path(0, 2, "E", "G", [(5, 2), (5, 5)], 0, 5, ["G"]); a.scramble([0, 1]); lv.append(a)
    a = L(7, 7, 1, "Zigzag", "Three mirrors, three turns. Only the scrambled ones need a click.")
    a.path(0, 5, "E", "B", [(2, 5), (2, 2), (5, 2)], 5, 5, ["B"]); a.scramble([0, 1, 2]); lv.append(a)
    a = L(8, 8, 1, "Twin Beams", "Two emitters, two receivers. Each beam has its own path.")
    a.path(0, 1, "E", "R", [(6, 1)], 6, 6, ["R"])
    a.path(0, 6, "E", "G", [(3, 6), (3, 3)], 5, 3, ["G"]); a.scramble([0, 2]); lv.append(a)
    a = L(8, 8, 1, "The Maze", "Four mirrors snake across the board. Trace the path in your head first.")
    a.path(0, 0, "S", "B", [(0, 6), (6, 6), (6, 2)], 2, 2, ["B"]); a.scramble([0, 1, 2]); lv.append(a)
    # Chapter 2: color, filter, mixing
    a = L(6, 6, 2, "Change of Color", "A filter changes the beam color. Red in, green out.")
    a.path(0, 2, "E", "R", [(4, 2)], 4, 5, ["G"], filter_at=(2, 2, "G")); a.scramble([0]); lv.append(a)
    a = L(7, 7, 2, "Blue Shift", "The receiver wants blue. The filter is on the way, use it.")
    a.path(0, 1, "E", "R", [(5, 1), (5, 5)], 1, 5, ["B"], filter_at=(3, 1, "B")); a.scramble([0, 1]); lv.append(a)
    a = L(7, 7, 2, "Mixing Yellow", "Red plus green makes yellow. Two beams must reach the same receiver.")
    # red: (0,1) E -> mirror (2,1) \ turns S -> mirror (2,3) \ turns E -> receiver (5,3)
    # green: (5,0) S straight into receiver (5,3). Union at receiver is red plus green, yellow.
    a.emitter(0, 1, "E", "R"); a.mirror(2, 1, "\\", scramble=True); a.mirror(2, 3, "\\", scramble=True)
    a.emitter(5, 0, "S", "G"); a.receiver(5, 3, ["R", "G"])
    lv.append(a)
    a = L(8, 8, 2, "Magenta Mix", "Red plus blue makes magenta. Bend the red beam down to meet the blue one.")
    a.emitter(0, 2, "E", "R"); a.mirror(3, 2, "\\", scramble=True); a.mirror(3, 5, "\\", scramble=True)
    a.emitter(6, 0, "S", "B"); a.receiver(6, 5, ["R", "B"])
    lv.append(a)
    a = L(8, 8, 2, "Cyan Crossing", "Green plus blue makes cyan. One beam turns twice, the other goes straight.")
    a.emitter(0, 6, "E", "G"); a.mirror(2, 6, "/", scramble=True); a.mirror(2, 3, "/", scramble=True)
    a.emitter(6, 0, "S", "B"); a.receiver(6, 3, ["G", "B"])
    # check: green (0,6) E to (2,6) '/' turns N to (2,3) '/' turns E to (6,3) receiver. Blue (6,0) S to (6,3). Good.
    lv.append(a)
    a = L(8, 8, 2, "White Light", "All three colors make white. Three beams, one receiver.")
    # red arrives from the west along row 4, green from the south along column 6,
    # blue from the north along column 6. No beam crosses another beam's mirror.
    a.emitter(0, 2, "E", "R"); a.mirror(2, 2, "\\", scramble=True); a.mirror(2, 4, "\\", scramble=True)
    a.emitter(6, 7, "N", "G"); a.emitter(6, 0, "S", "B"); a.receiver(6, 4, ["R", "G", "B"])
    lv.append(a)
    # Chapter 3: splitter + blocker
    a = L(7, 7, 3, "Split Decision", "A splitter divides one beam into two. Feed both receivers from one emitter.")
    a.emitter(0, 3, "E", "R"); a.splitter(3, 3)
    a.mirror(3, 1, "\\", scramble=True); a.receiver(5, 1, ["R"])
    a.mirror(3, 5, "/", scramble=True); a.receiver(5, 5, ["R"])
    # splitter at (3,3): incoming E splits N and S. N branch: (3,1) '\' E->N? '\' N->W, wrong. Need N branch turn E: incoming N, outgoing E is '/'. Fix below.
    a = L(7, 7, 3, "Split Decision", "A splitter divides one beam into two. Feed both receivers from one emitter.")
    a.emitter(0, 3, "E", "R"); a.splitter(3, 3)
    a.mirror(3, 1, "/", scramble=True); a.receiver(5, 1, ["R"])
    a.mirror(3, 5, "\\", scramble=True); a.receiver(5, 5, ["R"])
    # N branch: (3,3)->N to (3,1) '/' turns E to (5,1). S branch: (3,3)->S to (3,5) '\' turns E to (5,5). Good.
    lv.append(a)
    a = L(8, 8, 3, "Around the Wall", "A blocker stops the beam cold. Go around it, not through it.")
    a.path(0, 1, "E", "G", [(6, 1), (6, 6)], 1, 6, ["G"])
    a.blocker(3, 1); a.blocker(3, 3)
    # path row 1 is blocked at (3,1)! That breaks it. Blocker must be off path. Fix: blockers at (3,3) and (5,4) only.
    a = L(8, 8, 3, "Around the Wall", "A blocker stops the beam cold. Go around it, not through it.")
    a.path(0, 1, "E", "G", [(6, 1), (6, 6)], 1, 6, ["G"])
    a.blocker(3, 3); a.blocker(5, 4)
    a.scramble([0, 1]); lv.append(a)
    a = L(8, 8, 3, "Split and Bend", "Split the beam, then bend each half to its receiver.")
    a.emitter(0, 0, "S", "B"); a.splitter(0, 4)
    a.mirror(4, 4, "/", scramble=True); a.receiver(4, 1, ["B"])
    a.mirror(3, 4, "\\", scramble=False)  # on the east branch row 4: (0,4) E -> (3,4) '\' turns S? need check
    a = L(8, 8, 3, "Split and Bend", "Split the beam, then bend each half to its receiver.")
    a.emitter(4, 0, "S", "B"); a.splitter(4, 4)
    # east branch: (4,4) E -> mirror (7,4) '/' turns N -> receiver (7,1)
    a.mirror(7, 4, "/", scramble=True); a.receiver(7, 1, ["B"])
    # west branch: (4,4) W -> mirror (1,4) '\' turns N -> receiver (1,1)
    a.mirror(1, 4, "\\", scramble=True); a.receiver(1, 1, ["B"])
    a.blocker(2, 2); a.blocker(6, 6)
    lv.append(a)
    a = L(9, 9, 3, "Three Way Split", "One splitter, three receivers. Chain a second splitter on the north branch.")
    a.emitter(0, 4, "E", "R"); a.splitter(3, 4)
    a.mirror(3, 1, "/", scramble=True); a.splitter(6, 1)
    # second splitter at (6,1): incoming E splits N to receiver (6,0) and S to receiver (6,4)
    a.receiver(6, 0, ["R"]); a.receiver(6, 4, ["R"])
    a.mirror(3, 7, "\\", scramble=True); a.receiver(6, 7, ["R"])
    a.blocker(5, 5)
    lv.append(a)
    a = L(9, 9, 3, "Wall Maze", "Blockers fence the beam in. The only open lane is the right one.")
    a.path(0, 0, "E", "G", [(7, 0), (7, 7)], 2, 7, ["G"])
    a.blocker(4, 2); a.blocker(4, 4); a.blocker(2, 5)
    a.scramble([0, 1]); lv.append(a)
    a = L(9, 9, 3, "Split the Rainbow", "Split a beam, filter one half, and feed two different colors.")
    a.emitter(0, 4, "E", "R"); a.splitter(4, 4)
    a.mirror(4, 1, "/", scramble=True); a.receiver(7, 1, ["G"])
    a.mirror(4, 7, "\\", scramble=True); a.receiver(7, 7, ["R"])
    a.filter(6, 1, "G")
    # N branch: (4,4)->N (4,1) '/' E -> filter (6,1) G -> receiver (7,1) G. S branch: (4,4)->S (4,7) '\' E -> (7,7) R. Good.
    lv.append(a)
    # Chapter 4: combined
    a = L(8, 8, 4, "Full Spectrum", "Filter, split, and bend. Two colors from one red beam.")
    a.emitter(0, 2, "E", "R"); a.splitter(3, 2)
    a.mirror(3, 0, "/", scramble=True)  # N branch: (3,2)->N (3,0) '/' turns E? '/' N->E yes, but (3,0) is top row, receiver (6,0)
    a.receiver(6, 0, ["R"])
    a.mirror(3, 5, "\\", scramble=True); a.filter(5, 5, "B"); a.receiver(7, 5, ["B"])
    # S branch: (3,2)->S (3,5) '\' E -> filter (5,5) B -> (7,5) B. Good. N mirror not scrambled: keep, par counts only scrambled.
    lv.append(a)
    a = L(9, 9, 4, "Triple Mix", "Mix red and green, filter the third beam blue, and light them all.")
    a.emitter(0, 1, "E", "R"); a.mirror(3, 1, "\\", scramble=True); a.mirror(3, 4, "\\", scramble=True)
    a.emitter(6, 0, "S", "G"); a.receiver(6, 4, ["R", "G"])
    a.emitter(0, 7, "E", "R"); a.mirror(4, 7, "/", scramble=True); a.receiver(4, 8, ["B"])
    # third beam: (0,7)E -> (4,7) '/' N? '/' E->N, goes up not down. Need receiver above: use (4,5)? conflicts? (4,5) free. Change receiver to (4,5) with filter.
    a = L(9, 9, 4, "Triple Mix", "Mix red and green, filter the third beam blue, and light them all.")
    a.emitter(0, 1, "E", "R"); a.mirror(3, 1, "\\", scramble=True); a.mirror(3, 4, "\\", scramble=True)
    a.emitter(6, 0, "S", "G"); a.receiver(6, 4, ["R", "G"])
    a.emitter(0, 7, "E", "R"); a.mirror(4, 7, "/", scramble=True); a.filter(4, 6, "B"); a.receiver(4, 5, ["B"])
    # third: (0,7)E->(4,7) '/' N -> filter (4,6) B -> receiver (4,5) B. Good.
    lv.append(a)
    a = L(9, 9, 4, "Grand Split", "One beam, two receivers, a filter, and a wall in the way.")
    a.emitter(0, 4, "E", "G"); a.splitter(3, 4)
    a.mirror(3, 1, "/", scramble=True); a.filter(5, 1, "B"); a.receiver(6, 1, ["B"])
    a.mirror(3, 7, "\\", scramble=True); a.receiver(6, 7, ["G"])
    a.blocker(5, 2); a.blocker(5, 6)
    lv.append(a)
    a = L(9, 9, 4, "Prism Cross", "Two emitters cross the board. Each receiver wants a mixed color.")
    a.emitter(0, 2, "E", "R"); a.mirror(4, 2, "\\", scramble=True); a.mirror(4, 5, "\\", scramble=True)
    a.emitter(8, 0, "S", "B"); a.receiver(8, 5, ["R", "B"])
    # red: (0,2)E->(4,2)\ S->(4,5)/ E->(8,5). blue: (8,0)S->(8,5). Union at (8,5) = R+B magenta. Good.
    a.emitter(0, 8, "E", "G"); a.mirror(2, 8, "/", scramble=True); a.receiver(2, 6, ["G"])
    # green: (0,8)E->(2,8)/ N->(2,6). Good.
    lv.append(a)
    a = L(9, 9, 4, "The Gauntlet", "Everything at once: split, filter, mix, and a wall to dodge.")
    a.emitter(0, 3, "E", "R"); a.splitter(3, 3)
    a.mirror(3, 0, "/", scramble=True); a.receiver(6, 0, ["G"])
    a.filter(5, 0, "G")
    a.mirror(3, 6, "\\", scramble=True); a.receiver(6, 6, ["R"])
    a.blocker(5, 4)
    # N branch: (3,3)->N (3,0) '/' E -> filter (5,0) G -> (6,0) G. S branch: (3,3)->S (3,6) '\' E -> (6,6) R. Good.
    lv.append(a)
    a = L(9, 9, 4, "Final Prism", "The last puzzle. Three beams, one white receiver, and a split red beam.")
    # red arrives from the west along row 4, blue from the north along column 7,
    # green bends up and across to arrive from the south along column 7.
    a.emitter(0, 1, "E", "R"); a.mirror(2, 1, "\\", scramble=True); a.mirror(2, 4, "\\", scramble=True)
    a.emitter(0, 7, "E", "G"); a.mirror(5, 7, "/", scramble=True); a.mirror(5, 5, "/", scramble=False); a.mirror(7, 5, "/", scramble=True)
    a.emitter(7, 0, "S", "B"); a.receiver(7, 4, ["R", "G", "B"])
    a.blocker(4, 5); a.blocker(6, 1)
    lv.append(a)
    return lv

def main():
    levels = build()
    assert len(levels) == 24, f"expected 24 levels, got {len(levels)}"
    out = []
    for i, a in enumerate(levels, 1):
        solved = a.to_dict(solved=True)
        start = a.to_dict(solved=False)
        assert wins(solved), f"level {i} ({a.name}): solved state does not win"
        assert a.scrambled, f"level {i} ({a.name}): no scrambled mirrors, par would be 0"
        assert not wins(start), f"level {i} ({a.name}): scrambled state already wins"
        # apply recorded solution (rotate each scrambled mirror once) and check win
        fixed = copy.deepcopy(start)
        for idx in start["solution"]:
            m = fixed["mirrors"][idx]
            m["o"] = other(m["o"])
        assert wins(fixed), f"level {i} ({a.name}): recorded solution does not win"
        out.append(start)
        print(f"OK {i:2d} ch{a.chapter} {a.w}x{a.h} {a.name}: par={start['par']} solution={start['solution']}")
    with open("/home/hatch/workspace/hackathons-dec-2026/opengame/game/levels.json", "w") as f:
        json.dump(out, f, indent=1)
    print("Wrote levels.json with", len(out), "levels")
    # LEVELS.md
    lines = ["# Prism Path: Level List and Solutions", "",
             "24 levels in 4 chapters. Each level was built from a known solved state, then",
             "some mirrors were rotated 90 degrees to create the starting puzzle.",
             "The solution lists the mirror indexes (in the level mirror list, 0 based) to",
             "rotate once from the starting state. Par equals the number of scrambled mirrors.", ""]
    for i, a in enumerate(out, 1):
        lines.append(f"## Level {i}: {a['name']} (Chapter {a['chapter']}, {a['w']}x{a['h']}, par {a['par']})")
        lines.append(f"Hint: {a['hint']}")
        lines.append(f"Solution: rotate mirrors {a['solution']} once each ({a['par']} rotations).")
        lines.append("")
    with open("/home/hatch/workspace/hackathons-dec-2026/opengame/game/LEVELS.md", "w") as f:
        f.write("\n".join(lines))
    print("Wrote LEVELS.md")

if __name__ == "__main__":
    main()
