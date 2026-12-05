// The accessibility checks of a built site: `corepack pnpm run accessibility <built folder>` serves the folder with
// serve-dist.mjs and drives headless Chrome (CHROME, or google-chrome on PATH) through playwright-core, with no browser
// download. Every page the build wrote is checked:
// - axe-core's WCAG 2.0, 2.1 and 2.2 A and AA rules, in light and dark, at a desktop and a phone width;
// - reflow at 320 CSS px (WCAG 1.4.10): the page never scrolls sideways and no text is clipped by hidden overflow;
// - text at 200% (WCAG 1.4.4), zoom emulated as a narrower viewport at a higher device scale: from a desktop width the
//   page still reflows at 200% with nothing clipped, and every heading and paragraph reaches twice its size at some
//   zoom level up to 500%, the browser's maximum;
// - the skip link: the first Tab focuses a visible link to #main above the header, whose colours, once they stop
//   fading, pass axe's color-contrast rule in light and dark; Enter, then Tab, lands in main.
// Family mode's person pages share one template: with --tree <the tree file the build was made from>, the first page
// of each kind of person (creator, unnamed, former partner, deceased, living, in the file's order) gets every check,
// and the other person pages, the same template with other data, are not opened in the browser.
// The decision record is docs/decisions/2026-12-05-a-measured-accessibility-baseline.md. Any finding exits 1.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { createRequire } from "node:module";
import { availableParallelism } from "node:os";
import { delimiter, join, resolve, sep } from "node:path";
import { parseArgs } from "node:util";
import AxeBuilder from "@axe-core/playwright";
import { chromium } from "playwright-core";
import { serve } from "./serve-dist.mjs";

// axe-core has no wcag22a tag: WCAG 2.2's new level A criteria have no axe rule (axe-core's doc/API.md).
const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const SCHEMES = ["light", "dark"];
const DESKTOP = { width: 1440, height: 900 };
const PHONE = { width: 390, height: 844 };
const SIZES = [DESKTOP, PHONE];
// In this order: a person is of the first kind that fits.
const KINDS = ["creator", "unnamed", "former partner", "deceased", "living"];
const REFLOW = { width: 320, height: 640 };
// Zoom starts from two desktop widths, 1280 being WCAG 1.4.10's own (320 px is 1280 at 400%), and from the phone. The
// layout at 200% is checked from the desktops only: 200% of a 390 px phone is 195 CSS px, narrower than the 320 px
// WCAG asks content to reflow to, and phones zoom by pinching, which keeps the layout.
const ZOOM_BASES = [
  { width: 1440, height: 900, layout: true },
  { width: 1280, height: 800, layout: true },
  { width: 390, height: 844, layout: false },
];
const ZOOMS = [2, 2.5, 3, 4, 5]; // Chrome's zoom levels from 200% to its 500% maximum
const TEXT = "h1, h2, h3, p, li";
// As many pages at once as the machine can run, at most 8: on 16 cores 8 beat 4 and 2 (the accessibility decision
// record, Faster); GitHub's runner has 4.
const POOL = Math.min(availableParallelism(), 8);
// axe is asked for violations only, and runs in the page itself (legacy mode) rather than finishing in a second blank
// page: no page here can load a frame (default-src 'none'), the one thing legacy mode gives up.
const axe = (page) =>
  new AxeBuilder({ page }).options({ resultTypes: ["violations"] }).setLegacyMode(true);

const started = Date.now();
const { values: options, positionals } = parseArgs({
  allowPositionals: true,
  options: { tree: { type: "string" } },
});
const folder = resolve(positionals[0] ?? "dist");
const findings = [];
const notes = [];

/** The address the host serves a built page at. */
function address(name) {
  const path = name.split(sep).join("/");
  if (path === "index.html") return "/";
  return `/${path.replace(/(\/index)?\.html$/, "")}`;
}

const files = new Map(
  readdirSync(folder, { recursive: true })
    .filter((name) => name.endsWith(".html") && statSync(join(folder, name)).isFile())
    .map((name) => [address(name), name]),
);
const pages = [...files.keys()].sort();
if (pages.length === 0) {
  process.stderr.write(`${folder}: no built page to check\n`);
  process.exit(1);
}

/** A person's kind, by the fields of the tree file (CONTRIBUTING.md, Family tree data). */
function kindOf(person) {
  if (person.creator === true) return "creator";
  if (person.unnamed === true) return "unnamed";
  if (person.former === true) return "former partner";
  if (person.living !== true) return "deceased";
  return "living";
}

/** Every person of the tree file in its order: each family's root, then a partner, then the children, depth first. */
function people(tree) {
  const found = [];
  const walk = (entry) => {
    if (Array.isArray(entry)) {
      for (const item of entry) walk(item);
    } else if (entry !== null && typeof entry === "object") {
      if (typeof entry.id === "string") found.push(entry);
      walk(entry.partner);
      walk(entry.children ?? []);
    }
  };
  for (const family of tree.families ?? []) walk(family.root);
  return found;
}

// The person pages that get every check (by address, with their kind) and those not opened.
const sampled = new Map();
const unopened = new Set();
if (options.tree !== undefined) {
  const tree = JSON.parse(readFileSync(resolve(options.tree), "utf8"));
  for (const person of people(tree)) {
    const path = `/people/${person.id}`;
    const kind = kindOf(person);
    if (!pages.includes(path) || sampled.has(path)) continue;
    if (![...sampled.values()].includes(kind)) sampled.set(path, kind);
  }
  for (const kind of KINDS) {
    if (![...sampled.values()].includes(kind)) {
      findings.push(`/people: no person page of kind ${kind} in the build`);
    }
  }
  for (const path of pages) {
    if (path.startsWith("/people/") && !sampled.has(path)) unopened.add(path);
  }
}

// Every page, read from its built HTML without a browser: its first focusable element is the skip link to #main, and
// it has one <main id="main">. The skip link is the same markup on every page of a layout, so the browser checks it by
// keyboard on the first page of each group that shares the page's language, the link's markup and the element after
// it; a new layout or language is a new group.
const FOCUSABLE =
  /<(?:a\s[^>]*\bhref=|area\s[^>]*\bhref=|button\b|input\b(?![^>]*\btype="hidden")|select\b|textarea\b|summary\b|iframe\b|[a-z][a-z0-9-]*\s[^>]*\btabindex="[0-9]+")[^>]*>/i;
const groups = new Map();
for (const path of pages) {
  const html = readFileSync(join(folder, files.get(path)), "utf8");
  const body = html.slice(Math.max(0, html.search(/<body\b/i)));
  const first = FOCUSABLE.exec(body)?.[0];
  if (first === undefined || !/^<a\s[^>]*\bhref="#main"/i.test(first)) {
    const what = first === undefined ? "missing" : first.slice(0, 60);
    findings.push(`${path}: the first focusable element is ${what}, not a skip link to #main`);
  }
  const mains = body.match(/<main\b[^>]*>/gi) ?? [];
  if (mains.length !== 1 || !/\bid="main"/.test(mains[0])) {
    findings.push(`${path}: the page needs exactly one <main id="main">`);
  }
  if (unopened.has(path)) continue;
  const lang = /<html\b[^>]*\blang="([^"]*)"/i.exec(html)?.[1] ?? "";
  const link = /(<a\s[^>]*\bhref="#main"[^>]*>[^<]*<\/a>)\s*<([a-z][a-z0-9-]*)/i.exec(body);
  const key = [lang, link?.[1] ?? "no skip link", link?.[2] ?? ""].join(" | ");
  if (!groups.has(key)) groups.set(key, path);
}
const keyboard = new Set(groups.values());

/** CHROME, or the named program found on PATH. */
function chromePath() {
  const name = process.env.CHROME ?? "google-chrome";
  if (name.includes("/")) return name;
  for (const dir of (process.env.PATH ?? "").split(delimiter)) {
    try {
      if (statSync(join(dir, name)).isFile()) return join(dir, name);
    } catch {
      // not in this folder
    }
  }
  return name;
}

const require = createRequire(import.meta.url);
const playwrightVersion = require("playwright-core/package.json").version;
// ACCESSIBILITY_BUILT_FOR stands in for that version only in the checker's own tests, which cannot change Chrome's.
const targeted =
  process.env.ACCESSIBILITY_BUILT_FOR ??
  JSON.parse(
    readFileSync(
      join(require.resolve("playwright-core/package.json"), "..", "browsers.json"),
      "utf8",
    ),
  ).browsers.find((browser) => browser.name === "chromium").browserVersion;

const chrome = chromePath();
const updateStep =
  "move playwright-core to a release that supports this Chrome and is at least 7 days old (CONTRIBUTING.md)";
let browser;
try {
  browser = await chromium.launch({ executablePath: chrome, timeout: 60_000 });
} catch (error) {
  const reason = String(error?.message ?? error).split("\n")[0];
  process.stderr.write(`Chrome (${chrome}) did not launch or connect (${reason}): ${updateStep}\n`);
  process.exit(1);
}
const chromeVersion = browser.version();
process.stdout.write(
  `Chrome ${chromeVersion}, playwright-core ${playwrightVersion} (built for Chromium ${targeted})\n`,
);
if (Number.parseInt(chromeVersion, 10) > Number.parseInt(targeted, 10)) {
  process.stdout.write(
    `::warning::Chrome ${chromeVersion} is ahead of Chromium ${targeted}, which playwright-core ${playwrightVersion} is built for: ${updateStep}\n`,
  );
}

if (options.tree !== undefined) {
  const full = KINDS.flatMap((kind) =>
    [...sampled].filter(([, k]) => k === kind).map(([path]) => `${path} (${kind})`),
  );
  process.stdout.write(
    `person pages: every check on ${full.join(", ") || "none"}; the other ${unopened.size}, the same template, are not opened\n`,
  );
}

process.stdout.write(
  `skip link: the keyboard check on ${[...groups].map(([key, path]) => `${path} (${key.split(" | ")[0] || "no lang"})`).join(", ")}; every page read from its HTML\n`,
);

const { server, origin } = await serve(folder);

/** A fresh page at the given size, scheme and device scale, loaded with its fonts. */
async function open(path, { width, height }, scheme = "light", scale = 1) {
  const context = await browser.newContext({
    viewport: { width: Math.round(width), height: Math.round(height) },
    deviceScaleFactor: scale,
    colorScheme: scheme,
  });
  const page = await context.newPage();
  await page.goto(origin + path, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready.then(() => true));
  return { context, page };
}

/** Whether the page scrolls sideways, and every visible text clipped by an ancestor's hidden overflow. */
function layout() {
  const describe = (element) => {
    const parts = [];
    for (let e = element; e && e !== document.body && parts.length < 3; e = e.parentElement) {
      const classes = [...e.classList].slice(0, 2).map((c) => `.${CSS.escape(c)}`);
      parts.unshift(`${e.localName}${e.id ? `#${e.id}` : ""}${classes.join("")}`);
    }
    return parts.join(" > ");
  };
  // Text hidden on purpose for screen readers (the sr-only pattern) is clipped by design.
  const forReadersOnly = (element) => {
    for (let e = element; e; e = e.parentElement) {
      const style = getComputedStyle(e);
      const box = e.getBoundingClientRect();
      if (box.width <= 1 && box.height <= 1) return true;
      if (
        style.getPropertyValue("clip") === "rect(0px, 0px, 0px, 0px)" ||
        style.clipPath === "inset(50%)"
      )
        return true;
    }
    return false;
  };
  const clips = (value) => value === "hidden" || value === "clip";
  const clipped = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const element = node.parentElement;
    if (!node.data.trim() || !element) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const rects = [...range.getClientRects()].filter((r) => r.width > 0 && r.height > 0);
    if (rects.length === 0 || getComputedStyle(element).visibility === "hidden") continue;
    if (forReadersOnly(element)) continue;
    for (let a = element; a && a !== document.documentElement; a = a.parentElement) {
      const style = getComputedStyle(a);
      const x = clips(style.overflowX);
      const y = clips(style.overflowY);
      if (!x && !y) continue;
      const box = a.getBoundingClientRect();
      const left = box.left + Number.parseFloat(style.borderLeftWidth) - 1;
      const right = box.right - Number.parseFloat(style.borderRightWidth) + 1;
      const top = box.top + Number.parseFloat(style.borderTopWidth) - 1;
      const bottom = box.bottom - Number.parseFloat(style.borderBottomWidth) + 1;
      const outside = rects.some(
        (r) =>
          (x && (r.left < left || r.right > right)) || (y && (r.top < top || r.bottom > bottom)),
      );
      if (outside) {
        clipped.push(
          `"${node.data.trim().slice(0, 40)}" in ${describe(element)}, by ${describe(a)}`,
        );
        break;
      }
    }
  }
  return {
    scrollWidth: document.documentElement.scrollWidth,
    width: window.innerWidth,
    clipped,
  };
}

function layoutFindings(label, { scrollWidth, width, clipped }) {
  if (scrollWidth > width) {
    findings.push(
      `${label}: the page scrolls sideways (${scrollWidth} px wide in a ${width} px viewport)`,
    );
  }
  for (const text of clipped) findings.push(`${label}: text clipped by hidden overflow: ${text}`);
}

async function checkAxe(path, size, scheme) {
  const { context, page } = await open(path, size, scheme);
  try {
    const results = await axe(page).withTags(TAGS).analyze();
    for (const violation of results.violations) {
      for (const node of violation.nodes) {
        findings.push(
          `${path} [${scheme}, ${size.width} px]: axe ${violation.id}: ${node.target.join(" ")}: ${violation.helpUrl}`,
        );
      }
    }
  } finally {
    await context.close();
  }
}

async function checkReflow(path, scheme) {
  const { context, page } = await open(path, REFLOW, scheme);
  try {
    layoutFindings(`${path} [${scheme}, ${REFLOW.width} px reflow]`, await page.evaluate(layout));
  } finally {
    await context.close();
  }
}

/** Every heading and paragraph's font size, in device px, and whether it is shown. */
async function textSizes(page, scale) {
  return page.evaluate(
    ([selector, factor]) =>
      [...document.querySelectorAll(selector)].map((element) => ({
        tag: element.localName,
        text: element.textContent.trim().replace(/\s+/g, " ").slice(0, 40),
        size: Number.parseFloat(getComputedStyle(element).fontSize) * factor,
        shown: element.getClientRects().length > 0 && element.textContent.trim() !== "",
      })),
    [TEXT, scale],
  );
}

async function checkZoom(path, size) {
  const label = `${path} [${size.width} px zoomed]`;
  const base = await open(path, size);
  const at100 = await textSizes(base.page, 1);
  await base.context.close();
  const doubledAt = at100.map((t) => (t.shown ? null : 0)); // 0: not shown, nothing to double
  let ratiosAt200 = [];
  for (const zoom of ZOOMS) {
    if (zoom > 2 && doubledAt.every((level) => level !== null)) break;
    const view = { width: size.width / zoom, height: size.height / zoom };
    const { context, page } = await open(path, view, "light", zoom);
    try {
      const sizes = await textSizes(page, zoom);
      if (sizes.length !== at100.length) {
        findings.push(`${label}: the page has a different number of texts at ${zoom * 100}%`);
        return;
      }
      if (zoom === 2) {
        if (size.layout) {
          layoutFindings(`${path} [${size.width} px at 200%]`, await page.evaluate(layout));
        }
        ratiosAt200 = sizes
          .map((s, i) => (at100[i].shown && s.shown ? s.size / at100[i].size : null))
          .filter((ratio) => ratio !== null);
      }
      sizes.forEach((s, i) => {
        // A hundredth of a pixel of rounding is not a failure to double.
        if (doubledAt[i] === null && s.shown && s.size >= 2 * at100[i].size - 0.01)
          doubledAt[i] = zoom;
      });
    } finally {
      await context.close();
    }
  }
  doubledAt.forEach((level, i) => {
    if (level === null) {
      const t = at100[i];
      findings.push(`${label}: <${t.tag}> "${t.text}" never reaches twice its size by 500%`);
    }
  });
  if (ratiosAt200.length > 0) {
    const low = Math.min(...ratiosAt200).toFixed(2);
    const most = Math.max(0, ...doubledAt.filter((level) => level !== null));
    const last = at100[doubledAt.indexOf(most)];
    notes.push(
      `${label}: at 200% text is ${low}x or more; every text doubles by ${most * 100}%, last <${last.tag}> "${last.text}"`,
    );
  }
}

/** Wait until the focused element's colours are the same for 3 frames and nothing animates them; false after 3 s. */
function colorsSettle() {
  return new Promise((done) => {
    const link = document.activeElement;
    const read = () => {
      const style = getComputedStyle(link);
      return [style.color, style.backgroundColor, style.borderColor, style.outlineColor].join(" ");
    };
    const start = performance.now();
    let last = read();
    let still = 0;
    const frame = () => {
      const now = read();
      still = now === last ? still + 1 : 0;
      last = now;
      if (still >= 3 && link.getAnimations().length === 0) done(true);
      else if (performance.now() - start > 3_000) done(false);
      else requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  });
}

async function checkSkipLink(path, size, scheme) {
  const label = `${path} [${scheme}, ${size.width} px keyboard]`;
  const { context, page } = await open(path, size, scheme);
  try {
    const before = await page.evaluate(() => {
      const mains = document.querySelectorAll("main");
      const link = document.querySelector('a[href="#main"]');
      const box = link?.getBoundingClientRect();
      return {
        mains: mains.length,
        id: mains[0]?.id ?? null,
        hidden: box ? box.width <= 1 && box.height <= 1 : null,
      };
    });
    if (before.mains !== 1 || before.id !== "main") {
      findings.push(`${label}: the page needs exactly one <main id="main">`);
    }
    if (before.hidden === false) findings.push(`${label}: the skip link shows before it has focus`);
    await page.keyboard.press("Tab");
    const focused = await page.evaluate(() => {
      const active = document.activeElement;
      const box = active.getBoundingClientRect();
      const x = box.left + box.width / 2;
      const y = box.top + box.height / 2;
      const top = document.elementFromPoint(x, y);
      return {
        skip: active.localName === "a" && active.getAttribute("href") === "#main",
        what: `${active.localName}${active.getAttribute("href") ? ` to ${active.getAttribute("href")}` : ""}`,
        seen:
          box.width > 1 &&
          box.height > 1 &&
          box.left >= 0 &&
          box.top >= 0 &&
          box.right <= window.innerWidth &&
          box.bottom <= window.innerHeight,
        onTop: top !== null && (top === active || active.contains(top)),
      };
    });
    if (!focused.skip) {
      findings.push(`${label}: the first Tab focuses ${focused.what}, not a skip link to #main`);
      return;
    }
    if (!focused.seen)
      findings.push(`${label}: the focused skip link is not shown in the viewport`);
    if (!focused.onTop)
      findings.push(`${label}: the focused skip link is covered by another element`);
    // The site fades a link's colours in over 150 ms: measure them only once they stop changing.
    if (!(await page.evaluate(colorsSettle))) {
      findings.push(`${label}: the focused skip link's colours never settle`);
    }
    const contrast = await axe(page)
      .include('a[href="#main"]')
      .withRules(["color-contrast"])
      .analyze();
    for (const violation of contrast.violations) {
      findings.push(`${label}: axe color-contrast on the focused skip link: ${violation.helpUrl}`);
    }
    await page.keyboard.press("Enter");
    await page
      .waitForFunction(() => location.hash === "#main", null, { timeout: 5_000 })
      .catch(() => {});
    await page.keyboard.press("Tab");
    const after = await page.evaluate(() => ({
      hash: location.hash,
      inMain: document.querySelector("main")?.contains(document.activeElement) ?? false,
    }));
    if (after.hash !== "#main")
      findings.push(`${label}: Enter on the skip link did not go to #main`);
    if (!after.inMain) findings.push(`${label}: after the skip link, Tab does not land in main`);
  } finally {
    await context.close();
  }
}

const tasks = [];
for (const path of pages) {
  if (unopened.has(path)) continue;
  for (const size of SIZES) {
    for (const scheme of SCHEMES) tasks.push(() => checkAxe(path, size, scheme));
    if (keyboard.has(path)) {
      for (const scheme of SCHEMES) tasks.push(() => checkSkipLink(path, size, scheme));
    }
  }
  for (const base of ZOOM_BASES) tasks.push(() => checkZoom(path, base));
  for (const scheme of SCHEMES) tasks.push(() => checkReflow(path, scheme));
}

try {
  let next = 0;
  await Promise.all(
    Array.from({ length: POOL }, async () => {
      while (next < tasks.length) {
        const task = tasks[next++];
        await task();
      }
    }),
  );
} finally {
  await browser.close();
  server.close();
}

for (const note of notes.sort()) process.stdout.write(`${note}\n`);
for (const finding of findings.sort()) process.stderr.write(`${finding}\n`);
const seconds = ((Date.now() - started) / 1000).toFixed(1);
process.stdout.write(
  `${pages.length} pages, ${tasks.length} checks, ${findings.length} findings, ${seconds} s\n`,
);
process.exitCode = findings.length > 0 ? 1 : 0;
