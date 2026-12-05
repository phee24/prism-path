# Prism Path: Level List and Solutions

24 levels in 4 chapters. Each level was built from a known solved state, then
a random subset of the on-path mirrors was rotated 90 degrees to create the
starting puzzle. At least one on-path mirror stays unscrambled in every level,
so rotating every mirror once never wins. Decoy mirrors sit off every solved
beam path and are never scrambled. The recorded solution is the unique
minimal solution: a breadth first search over mirror orientations proves no
shorter rotation set wins, and no other rotation set of the same length wins.
The solution lists the mirror indexes (in the level mirror list, 0 based) to
rotate once from the starting state. Par equals the number of scrambled mirrors.

## Level 1: First Light (Chapter 1, 6x6, 2 mirrors, par 1)
Hint: Click a mirror to rotate it. Guide the beam to the receiver.
Solution: rotate mirrors [1] once each (1 rotations).

## Level 2: Two Turns (Chapter 1, 6x6, 3 mirrors, par 2)
Hint: Trace the beam from the emitter. Where it stops, a mirror is wrong.
Solution: rotate mirrors [1, 2] once each (2 rotations).

## Level 3: Long Way Round (Chapter 1, 7x7, 4 mirrors, par 2)
Hint: A longer path has more turns. Trace the beam from the emitter.
Solution: rotate mirrors [1, 2] once each (2 rotations).

## Level 4: Zigzag (Chapter 1, 7x7, 4 mirrors, par 2)
Hint: A zigzag path bends again and again. Follow each bend.
Solution: rotate mirrors [0, 2] once each (2 rotations).

## Level 5: Twin Beams (Chapter 1, 8x8, 4 mirrors, par 2)
Hint: Each beam has its own path. Trace them one at a time.
Solution: rotate mirrors [1, 2] once each (2 rotations).

## Level 6: The Maze (Chapter 1, 8x8, 4 mirrors, par 2)
Hint: A long path snakes across the board. Trace it in your head first.
Solution: rotate mirrors [0, 2] once each (2 rotations).

## Level 7: Change of Color (Chapter 2, 6x6, 4 mirrors, par 2)
Hint: A filter changes the beam color. Red in, green out.
Solution: rotate mirrors [0, 2] once each (2 rotations).

## Level 8: Blue Shift (Chapter 2, 7x7, 5 mirrors, par 3)
Hint: The receiver wants blue. The filter is on the way, use it.
Solution: rotate mirrors [0, 1, 3] once each (3 rotations).

## Level 9: Mixing Yellow (Chapter 2, 7x7, 5 mirrors, par 3)
Hint: Red plus green makes yellow. Both beams must reach the same receiver.
Solution: rotate mirrors [0, 1, 3] once each (3 rotations).

## Level 10: Magenta Mix (Chapter 2, 8x8, 6 mirrors, par 3)
Hint: Red plus blue makes magenta. Bend the red beam down to meet the blue one.
Solution: rotate mirrors [1, 2, 4] once each (3 rotations).

## Level 11: Cyan Crossing (Chapter 2, 8x8, 6 mirrors, par 3)
Hint: Green plus blue makes cyan. Trace the green beam through its bends.
Solution: rotate mirrors [0, 1, 3] once each (3 rotations).

## Level 12: White Light (Chapter 2, 8x8, 7 mirrors, par 3)
Hint: All colors together make white. Every beam must arrive.
Solution: rotate mirrors [0, 2, 3] once each (3 rotations).

## Level 13: Split Decision (Chapter 3, 7x7, 6 mirrors, par 3)
Hint: A splitter divides one beam. Feed every receiver from the same emitter.
Solution: rotate mirrors [0, 1, 3] once each (3 rotations).

## Level 14: Around the Wall (Chapter 3, 8x8, 7 mirrors, par 3)
Hint: A blocker stops the beam cold. The open lane winds around them.
Solution: rotate mirrors [0, 3, 4] once each (3 rotations).

## Level 15: Split and Bend (Chapter 3, 8x8, 8 mirrors, par 5)
Hint: Split the beam, then bend each half to its receiver.
Solution: rotate mirrors [0, 1, 2, 3, 5] once each (5 rotations).

## Level 16: Three Way Split (Chapter 3, 9x9, 9 mirrors, par 4)
Hint: A splitter can feed another splitter. Follow the branches.
Solution: rotate mirrors [1, 2, 3, 4] once each (4 rotations).

## Level 17: Wall Maze (Chapter 3, 9x9, 9 mirrors, par 4)
Hint: Blockers fence the beam in. Find the lane that stays open.
Solution: rotate mirrors [0, 2, 3, 4] once each (4 rotations).

## Level 18: Split the Rainbow (Chapter 3, 9x9, 10 mirrors, par 5)
Hint: Split a beam, filter one half, and feed different colors.
Solution: rotate mirrors [0, 2, 3, 4, 5] once each (5 rotations).

## Level 19: Full Spectrum (Chapter 4, 8x8, 8 mirrors, par 4)
Hint: Filter, split, and bend. Every color comes from a single red beam.
Solution: rotate mirrors [0, 2, 3, 4] once each (4 rotations).

## Level 20: Triple Mix (Chapter 4, 9x9, 10 mirrors, par 5)
Hint: Mix red and green, filter the other beam blue, and light them all.
Solution: rotate mirrors [0, 2, 3, 4, 6] once each (5 rotations).

## Level 21: Grand Split (Chapter 4, 9x9, 11 mirrors, par 6)
Hint: A beam, a filter, and a wall in the way. Split it and bend both halves.
Solution: rotate mirrors [1, 2, 3, 4, 5, 6] once each (6 rotations).

## Level 22: Prism Cross (Chapter 4, 9x9, 12 mirrors, par 6)
Hint: Beams cross the board. Each receiver wants its own color.
Solution: rotate mirrors [0, 2, 3, 4, 6, 8] once each (6 rotations).

## Level 23: The Gauntlet (Chapter 4, 9x9, 13 mirrors, par 7)
Hint: Everything at once: split, filter, mix, and a wall to dodge.
Solution: rotate mirrors [0, 1, 2, 3, 6, 7, 8] once each (7 rotations).

## Level 24: Final Prism (Chapter 4, 9x9, 14 mirrors, par 8)
Hint: The last puzzle. Every beam must reach the white receiver.
Solution: rotate mirrors [0, 1, 3, 4, 5, 6, 7, 12] once each (8 rotations).
