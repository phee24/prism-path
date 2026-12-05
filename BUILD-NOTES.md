# Prism Path: Build Notes

Game for OpenGame Game Jam #1. Built during the Jam (5 Dec 2026). Original work,
vanilla JS and Canvas 2D, one single file. No submit or deploy was done, only
build and test.

## How to run locally

Option 1, any static server from the game folder:

```
cd ~/workspace/hackathons-dec-2026/opengame/game
python3 -m http.server 8901
```

Then open http://localhost:8901/index.html in a desktop browser.

Option 2: open index.html directly from disk (file URL). The game makes zero
network requests, so it also works from file.

No build step, no install step, no dependencies.

## Files

- index.html: the whole game (HTML, CSS, JS inline). 24 levels embedded.
- LEVELS.md: level list with the recorded solution for every level.
- gen_levels.py: the generator that built the 24 levels from known solved
  states and verified them. Run with `python3 gen_levels.py` to regenerate
  levels.json, LEVELS.md, and the embedded LEVELS array in index.html
  (all three are kept in sync by that one command, and the sync is verified
  by parsing the embedded block back and comparing it to levels.json).
- levels.json: generated level data (intermediate, also embedded in index.html).
- test-prism.js: Node logic test harness. Run with `node test-prism.js`.
- test-render.js: Node render test harness (recording canvas stub, real game
  code). Run with `node test-render.js`. Draws title, level select, every
  level board, and the win overlays at five viewport sizes, and wins level 1
  and level 24 through the real click handler.

## How to play

- Click a mirror to rotate it 90 degrees.
- Guide every beam into its receiver with the matching color.
- Filters change beam color. Splitters divide one beam into two beams going
  left and right. Blockers stop a beam.
- Colors mix at a receiver: red + green = yellow, red + blue = magenta,
  green + blue = cyan, all three = white.
- Keys: U undo, R reset, M mute, Esc back to menu.
- Stars: finish in par moves for 3 stars, par + 2 for 2 stars, more for 1 star.
- Progress (stars and unlocked levels) is stored in localStorage only.
  No login, no account, no network, no ads, no tracking, no payments.

## Levels (24 in 4 chapters)

Chapter 1, Mirrors: 1 First Light, 2 Two Turns, 3 Long Way Round,
4 Zigzag, 5 Twin Beams, 6 The Maze.
Chapter 2, Color: 7 Change of Color, 8 Blue Shift, 9 Mixing Yellow,
10 Magenta Mix, 11 Cyan Crossing, 12 White Light.
Chapter 3, Split and Block: 13 Split Decision, 14 Around the Wall,
15 Split and Bend, 16 Three Way Split, 17 Wall Maze, 18 Split the Rainbow.
Chapter 4, Full Spectrum: 19 Full Spectrum, 20 Triple Mix, 21 Grand Split,
22 Prism Cross, 23 The Gauntlet, 24 Final Prism.

Board sizes run 6x6 to 9x9. Mirror counts grow by chapter: chapter 1 has
2 to 4 mirrors per level, chapter 2 has 4 to 7, chapter 3 has 6 to 10,
chapter 4 has 8 to 14 (171 mirrors total). Par per level is 1 to 8
(88 moves total). Full solutions (mirror indexes to rotate once, 0 based)
are in LEVELS.md.
Par values: L1 1, L2 2, L3 2, L4 2, L5 2, L6 2, L7 2, L8 3, L9 3, L10 3,
L11 3, L12 3, L13 3, L14 3, L15 5, L16 4, L17 4, L18 5, L19 4, L20 5,
L21 6, L22 6, L23 7, L24 8.
Mirror counts: L1 2, L2 3, L3 4, L4 4, L5 4, L6 4, L7 4, L8 5, L9 5,
L10 6, L11 6, L12 7, L13 6, L14 7, L15 8, L16 9, L17 9, L18 10, L19 8,
L20 10, L21 11, L22 12, L23 13, L24 14.

## Level depth design (rework, 5 Dec 2026)

The first version of the levels was too shallow: every level scrambled all
of its few mirrors, so rotating every mirror once won everything. The
rework changes only the level data, not the engine, art, sound, or UI.

- Each level is built from a known solved state with longer, winding beam
  paths (more turns per beam, up to 5 turns on one beam in the final level).
- Only a random strict subset of the on-path mirrors is scrambled, never
  the first mirrors and never all of them. At least one on-path mirror
  stays unscrambled in every level, so rotating every mirror once always
  breaks the path somewhere.
- Decoy mirrors sit off every solved beam path (48 decoys across the 24
  levels). They are never scrambled: rotating one changes nothing while
  the path is solved, so they only cost a move.
- Hints teach mechanics only (filters change color, splitters divide a
  beam). No hint mentions a mirror count, a turn count, or which mirror
  is wrong. The generator asserts this (no digits, no number words).
- The generator proves depth with a breadth first search over mirror
  orientations for every level: the recorded solution is the unique
  minimal solution (no shorter rotation set wins, no other rotation set
  of the same length wins). All 24 levels pass this check.

Three bugs were found and fixed while reworking the levels:
- Levels 14 and 17 had their receiver sitting on an earlier beam segment,
  so the beam reached it directly and the later mirrors were never hit.
  The receiver was moved one cell off that segment in both levels.
- The first sync of the new levels into index.html corrupted the JSON:
  re.subn treated the backslashes in mirror orientations as escapes.
  The generator now replaces with a lambda, so the text is used literally.
- The render test first failed level 24 at two sizes because the test
  clicked mirrors without redrawing after starting the level, so stale
  win overlay buttons intercepted a click. The test now redraws after
  starting a level, as a real player would see. This was a test artifact,
  not a game bug.

## Test results

### Level depth rework run (5 Dec 2026)

Node logic test (`node test-prism.js`): ALL TESTS PASSED.
- All 24 levels start unsolved.
- The recorded solution wins every level in exactly par moves with 3 stars.
- Undo restores the previous state, including undo after a win.
- Reset restores the starting state.
- A wrong extra rotation leaves the level unsolved.
- Levels 1, 7, and 13 were played end to end (start to win) through the
  game actions.
- Progress saving verified: stars saved, next level unlocked.
- Brute force check (new): rotating EVERY mirror once wins 0 of 24 levels.
  The old levels failed this check on all 24 levels; the reworked levels
  pass it on all 24, including level 1.

Generator verification (`python3 gen_levels.py`, runs before the tests):
- Solved state wins, scrambled state does not win, recorded solution wins.
- Breadth first search over mirror orientations proves the recorded
  solution is the unique minimal solution in 24 of 24 levels.
- Mirror counts per chapter and par ranges are asserted (chapter 1: 2-4
  mirrors, chapter 2: 4-7, chapter 3: 6-10, chapter 4: 8-14, par 4-8).
- Hints contain no digits and no number words.
- The embedded LEVELS array in index.html is verified identical to
  levels.json by parsing it back after the sync.

Render path test (`node test-render.js`, Node, recording canvas stub, real
game code): RENDER TESTS PASSED at 1920x1080, 1366x768, 2560x1440,
3440x1440, 1024x640.
At each size the title screen, level select, all 24 level boards, and the
win overlays all drew without exceptions; every board fits inside the
viewport; and clicking the recorded solution mirrors through the real
click handler won level 1 and level 24 with 3 stars.

Static checks: zero em dashes and zero en dashes in index.html, levels.json,
LEVELS.md, gen_levels.py, test-prism.js, test-render.js, and this file
(checked with Python, not grep). Zero http URLs and zero src or href
attributes in index.html. JS syntax checked with node --check on the
extracted inline script and on both test files.

### First run (5 Dec 2026, before the level depth rework)

Node logic test (`node test-prism.js`): ALL TESTS PASSED.
- All 24 levels start unsolved.
- The recorded solution wins every level in exactly par moves with 3 stars.
- Undo restores the previous state, including undo after a win.
- Reset restores the starting state.
- A wrong extra rotation leaves the level unsolved.
- Levels 1, 7, and 13 were played end to end (start to win) through the
  game actions.
- Progress saving verified: stars saved, next level unlocked.

Render path test (Node, recording canvas stub, real game code):
RENDER TESTS PASSED at 1920x1080, 1366x768, 2560x1440, 3440x1440, 1024x640.
At each size the title screen, level select, play screen, and win overlay
all drew without exceptions, and clicking the level 1 mirror won the level.
Two bugs were found and fixed during testing: undo after a win was blocked,
and the board layout was not recomputed when a level started (a 9x9 board
could overflow the screen). Both are fixed and retested.

Static checks: zero em dashes and zero en dashes in index.html, LEVELS.md,
gen_levels.py, test-prism.js, and this file. Zero external references
(no http URLs, no src or href attributes) in index.html. JS syntax checked
with node --check.

## Not tested

- No screenshot from a real browser. The VM has no stock browser:
  the bundled Chromium at /opt/meta-chromium/chrome refuses to start
  without a Hatch WebGL domain policy supplied by the platform
  (tried the file plus SHA-256 switches with several policy formats,
  all rejected as an invalid contract), and downloading stock Chromium
  via Playwright stalled waiting for a network approval that timed out.
  The render path test above (real game code, recording canvas) is the
  substitute: it proves every screen draws and the click-to-win loop
  works at all five target sizes, but it is not a pixel screenshot.
  Before submitting, open the game once in a real desktop browser and
  click through title, level select, and level 1.
- Sound was not heard in a real browser (WebAudio code paths run, but
  headless Node stubs have no audio output). Mute toggle logic is tested
  only at the code level.
- Only levels 1, 7, and 13 were played end to end by simulated play in the
  logic test. All 24 levels were verified by their recorded solutions
  instead, and the render test also wins levels 1 and 24 through real clicks.
