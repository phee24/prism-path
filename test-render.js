#!/usr/bin/env node
/* Prism Path render test: loads the real index.html JS with a recording
   canvas stub and draws every screen at five viewport sizes. No browser
   needed. Checks: (a) title, level select, play screen, and win overlay
   all draw without exceptions at each size, (b) every level board fits
   inside the viewport at each size, (c) clicking the recorded solution
   mirrors wins level 1 and level 24 through the real click handler. */
const fs = require("fs");
const html = fs.readFileSync(__dirname + "/index.html", "utf8");
const js = html.match(/<script>([\s\S]*)<\/script>/)[1];

// Recording canvas stub: every ctx call is logged, fillText text is kept.
const texts = [];
const gradStub = { addColorStop() {} };
const ctxStub = new Proxy({}, {
  get(t, k) {
    if (k === "createLinearGradient") return () => gradStub;
    if (k === "measureText") return () => ({ width: 0 });
    if (k === "fillText") return function (txt) { texts.push(String(txt)); };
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
  innerWidth: 1920, innerHeight: 1080, devicePixelRatio: 1,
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

const sizes = [[1920, 1080], [1366, 768], [2560, 1440], [3440, 1440], [1024, 640]];
for (const [w, h] of sizes) {
  window.innerWidth = w; window.innerHeight = h;
  resize();
  check(W === w && H === h, "viewport " + w + "x" + h + " did not resize (got " + W + "x" + H + ")");

  // (a) title screen
  texts.length = 0;
  screen = "title";
  frame(performance.now());
  check(texts.some(t => t.indexOf("PRISM PATH") >= 0), w + "x" + h + ": title did not draw PRISM PATH");
  check(buttons.length === 2, w + "x" + h + ": title should have 2 buttons, got " + buttons.length);

  // (a) level select screen
  texts.length = 0;
  screen = "select";
  frame(performance.now());
  check(texts.some(t => t.indexOf("Choose a Level") >= 0), w + "x" + h + ": select did not draw");
  check(buttons.length === 25, w + "x" + h + ": select should have 25 buttons, got " + buttons.length);

  // (b) every level board draws and fits inside the viewport
  for (let i = 0; i < 24; i++) {
    startLevel(i);
    frame(performance.now());
    const lv = LEVELS[i];
    check(layout.cell >= 24, w + "x" + h + " level " + (i + 1) + ": cell " + layout.cell + " < 24");
    check(layout.ox >= 0 && layout.oy >= 0,
      w + "x" + h + " level " + (i + 1) + ": board origin negative (" + layout.ox + "," + layout.oy + ")");
    check(layout.ox + layout.cell * lv.w <= w,
      w + "x" + h + " level " + (i + 1) + ": board overflows right edge");
    check(layout.oy + layout.cell * lv.h <= h,
      w + "x" + h + " level " + (i + 1) + ": board overflows bottom edge");
  }

  // (c) click-to-win level 1 through the real click handler.
  // Redraw after starting the level so the clickable buttons are the
  // current HUD buttons, not a stale win overlay from the previous level.
  startLevel(0);
  frame(performance.now());
  LEVELS[0].solution.forEach(idx => {
    const m = LEVELS[0].mirrors[idx];
    const c = cellCenter(m.x, m.y);
    handleClick(c.x, c.y);
  });
  check(won && winStars === 3, w + "x" + h + ": clicking level 1 solution did not win with 3 stars");
  texts.length = 0;
  frame(performance.now());
  check(texts.some(t => t.indexOf("Level Complete!") >= 0), w + "x" + h + ": win overlay did not draw");

  // (c) click-to-win level 24 (biggest board, most mirrors) the same way
  startLevel(23);
  frame(performance.now());
  LEVELS[23].solution.forEach(idx => {
    const m = LEVELS[23].mirrors[idx];
    const c = cellCenter(m.x, m.y);
    handleClick(c.x, c.y);
  });
  check(won && winStars === 3, w + "x" + h + ": clicking level 24 solution did not win with 3 stars");
  texts.length = 0;
  frame(performance.now());
  check(texts.some(t => t.indexOf("You finished Prism Path!") >= 0),
    w + "x" + h + ": final win overlay did not draw");

  console.log("RENDER OK " + w + "x" + h + ": title, select, 24 boards, click-to-win L1 and L24");
}

console.log(failures === 0 ? "RENDER TESTS PASSED" : failures + " FAILURES");
process.exit(failures === 0 ? 0 : 1);
