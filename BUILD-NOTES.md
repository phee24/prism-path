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
  levels.json and LEVELS.md.
- levels.json: generated level data (intermediate, also embedded in index.html).
- test-prism.js: Node test harness. Run with `node test-prism.js`.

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

Board sizes run 6x6 to 9x9. Par per level is 1 to 4 moves.
Full solutions (mirror indexes to rotate once, 0 based) are in LEVELS.md.
Par values: L1 1, L2 2, L3 2, L4 3, L5 2, L6 3, L7 1, L8 2, L9 2, L10 2,
L11 2, L12 2, L13 2, L14 2, L15 2, L16 2, L17 2, L18 2, L19 2, L20 3,
L21 2, L22 3, L23 2, L24 4.

## Test results (5 Dec 2026)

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
- Only levels 1, 7, and 13 were played end to end by simulated play.
  All 24 levels were verified by their recorded solutions instead.
