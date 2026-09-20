import test from "node:test";
import assert from "node:assert/strict";
import { installPageHorizontalScroll } from "../../web/js/page_horizontal_scroll.js";

function fixture(pageWidth, viewportWidth) {
  const listeners = new Map();
  const windowListeners = new Map();
  const classes = new Set();
  const bar = {
    hidden: true, scrollLeft: 0,
    addEventListener(name, callback) { listeners.set(name, callback); },
    removeEventListener(name) { listeners.delete(name); },
  };
  const content = { style: {} };
  const page = { scrollWidth: pageWidth, scrollLeft: 0 };
  const body = {
    scrollWidth: pageWidth,
    classList: { toggle(name, enabled) { enabled ? classes.add(name) : classes.delete(name); } },
  };
  const doc = {
    documentElement: { clientWidth: viewportWidth }, scrollingElement: page, body,
    getElementById(id) { return id === "page-horizontal-scroll" ? bar : content; },
  };
  const win = {
    addEventListener(name, callback) { windowListeners.set(name, callback); },
    removeEventListener(name) { windowListeners.delete(name); },
  };
  return { bar, content, page, body, doc, win, classes, listeners, windowListeners };
}

test("bottom scrollbar appears only when zoomed viewport is narrower than dashboard", () => {
  const ui = fixture(1244, 960);
  const dispose = installPageHorizontalScroll(ui.doc, ui.win);
  assert.equal(ui.bar.hidden, false);
  assert.equal(ui.content.style.width, "1244px");
  assert.equal(ui.classes.has("has-page-horizontal-scroll"), true);
  ui.bar.scrollLeft = 170;
  ui.listeners.get("scroll")();
  assert.equal(ui.page.scrollLeft, 170);
  ui.page.scrollLeft = 284;
  ui.windowListeners.get("scroll")();
  assert.equal(ui.bar.scrollLeft, 284);

  ui.doc.documentElement.clientWidth = 1440;
  ui.windowListeners.get("resize")();
  assert.equal(ui.bar.hidden, true);
  assert.equal(ui.classes.has("has-page-horizontal-scroll"), false);
  dispose();
  assert.equal(ui.listeners.size, 0);
  assert.equal(ui.windowListeners.size, 0);
});
