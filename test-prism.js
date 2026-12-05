#!/usr/bin/env node
/* Prism Path test harness: loads the real index.html JS with DOM stubs and
   plays every level from its recorded solution. No browser needed.
   Checks: (a) recorded solution wins every level, (b) no level starts solved,
   (c) undo and reset work, (d) a wrong extra rotation breaks the win,
   (e) end to end play, (f) progress saving, (g) brute force: rotating
   EVERY mirror once must not win any level. */
const fs = require("fs");
const html = fs.readFileSync(__dirname + "/index.html", "utf8");
const js = html.match(/<script>([\s\S]*)<\/script>/)[1];

// DOM stubs
const gradStub = { addColorStop() {} };
const ctxStub = new Proxy({}, {
  get(t, k) {
    if (k === "createLinearGradient") return () => gradStub;
    if (k === "measureText") return () => ({ width: 0 });
    if (typeof k === "string") return function () {};
    return undefined;
  },
  set() { return true; }
});
const canvasStub = {
  getContext: () => ctxStub,
  addEventListener() {},
  getBoundingClientRect: () => ({ left: 0, top: 0 }),
  style: {}
};
global.document = { getElementById: () => canvasStub };
global.window = {
  innerWidth: 1366, innerHeight: 768, devicePixelRatio: 1,
  addEventListener() {}, AudioContext: undefined, webkitAudioContext: undefined
};
global.localStorage = {
  _d: {}, getItem(k) { return this._d[k] || null; },
  setItem(k, v) { this._d[k] = String(v); }
};
global.requestAnimationFrame = () => {}; // do not loop
global.performance = { now: () => Date.now() };

const vm = require("vm");
vm.runInThisContext(js, { filename: "index.html-inline.js" });

let failures = 0;
function check(cond, msg) {
  if (!cond) { failures++; console.log("FAIL:", msg); }
}

check(LEVELS.length === 24, "expected 24 levels, got " + LEVELS.length);
const chapters = {};
LEVELS.forEach((lv, i) => {
  chapters[lv.chapter] = (chapters[lv.chapter] || 0) + 1;
  check(lv.w >= 6 && lv.w <= 9 && lv.h >= 6 && lv.h <= 9, "level " + (i + 1) + " size out of range");
  check(lv.par === lv.solution.length, "level " + (i + 1) + " par != solution length");
  check(lv.solution.length > 0, "level " + (i + 1) + " has empty solution");
});

// (a) + (b): every level starts unsolved and its recorded solution wins with 3 stars
for (let i = 0; i < 24; i++) {
  startLevel(i);
  check(!trace.won, "level " + (i + 1) + " (" + LEVELS[i].name + ") starts already solved");
  LEVELS[i].solution.forEach(idx => rotateMirror(idx));
  check(trace.won, "level " + (i + 1) + " (" + LEVELS[i].name + ") solution does not win");
  check(rotations === LEVELS[i].par, "level " + (i + 1) + " rotations " + rotations + " != par " + LEVELS[i].par);
  check(winStars === 3, "level " + (i + 1) + " stars " + winStars + " != 3 at par");
  if (trace.won) console.log("OK level " + (i + 1) + " " + LEVELS[i].name + ": won in " + rotations + " moves, " + winStars + " stars");
}

// (c) undo and reset on level 1, including undo after a win
startLevel(0);
LEVELS[0].solution.forEach(idx => rotateMirror(idx));
check(trace.won, "level 1 should win after its recorded solution");
undo();
check(!trace.won && rotations === 0 && !won, "undo after win did not restore level 1 start state");
LEVELS[0].solution.forEach(idx => rotateMirror(idx));
resetLevel();
check(!trace.won && rotations === 0, "reset did not restore level 1 start state");

// (d) a wrong extra rotation leaves the level unsolved (level 4, rotate mirror 0 twice)
startLevel(3);
rotateMirror(0);
rotateMirror(0);
check(!trace.won && rotations === 2, "level 4 should be unsolved after rotating mirror 0 twice");

// (e) play 3 full levels end to end through the public actions, incl. chapter starts
[0, 6, 12].forEach(i => {
  startLevel(i);
  LEVELS[i].solution.forEach(idx => rotateMirror(idx));
  check(trace.won, "end to end play failed on level " + (i + 1));
  console.log("PLAYED level " + (i + 1) + " (" + LEVELS[i].name + ") start to win");
});

// (f) progress saved: level 1 completed with 3 stars, level 2 unlocked
check(progress.stars[0] === 3, "progress stars for level 1 not saved");
check(progress.unlocked >= 2, "level 2 not unlocked after finishing level 1");

// (g) brute force: rotating EVERY mirror once must not win any level.
// At least one on-path mirror stays unscrambled in every level, so the
// "click everything" strategy always breaks the path somewhere.
let bruteWins = 0;
for (let i = 0; i < 24; i++) {
  startLevel(i);
  LEVELS[i].mirrors.forEach((m, idx) => rotateMirror(idx));
  if (trace.won) {
    bruteWins++;
    console.log("BRUTE FORCE WINS level " + (i + 1) + " (" + LEVELS[i].name + ")");
  }
}
check(bruteWins === 0, "brute force (rotate every mirror once) wins " + bruteWins + " levels");
if (bruteWins === 0) console.log("BRUTE FORCE CHECK PASSED: rotating every mirror once wins 0 of 24 levels");

console.log(failures === 0 ? "ALL TESTS PASSED" : failures + " FAILURES");
process.exit(failures === 0 ? 0 : 1);
