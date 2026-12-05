# Prism Path

A laser mirror puzzle game for OpenGame Game Jam #1. Guide colored laser beams through mirrors, filters and splitters to light every receiver. Rotate mirrors, mix colors, and solve 24 handcrafted puzzles across 4 chapters.

## Play

Open `index.html` in a desktop browser, or serve the folder with any static server:

```
python3 -m http.server 8901
```

Then open http://localhost:8901/index.html

- Click a mirror to rotate it 90 degrees.
- Guide every beam into its receiver with the matching color.
- Filters change beam color. Splitters divide one beam into two. Blockers stop a beam.
- Colors mix at a receiver: red + green = yellow, red + blue = magenta, green + blue = cyan, all three = white.
- Keys: U undo, R reset, M mute, Esc back to menu.
- Stars: finish in par moves for 3 stars, par + 2 for 2 stars, more for 1 star.
- Progress is stored in localStorage only. No login, no account, no network, no ads, no tracking, no payments.

## Build

One self contained `index.html` (vanilla JS + Canvas 2D, no dependencies, no external resources). No build step.

- `LEVELS.md`: level list with the recorded solution for every level.
- `gen_levels.py`: generator that built the 24 levels from known solved states and verified them.
- `levels.json`: generated level data (also embedded in index.html).
- `test-prism.js`: Node test harness (`node test-prism.js`).

## Jam

Entry for OpenGame Game Jam #1 (Vesper Tech, Inc.). Built during the Jam, 5 Dec 2026. Genre: Puzzle and Casual.
