// The public site's menu and footer, by finger and by keyboard: `corepack pnpm run menu <built folder>` serves the folder
// with serve-dist.mjs and drives headless Chrome (CHROME, or google-chrome on PATH) through playwright-core. On a phone:
// the button opens and closes the menu, Escape closes it and gives the button the focus back, a tap on each of its links
// brings the visitor to the section with nothing over it, an open menu goes when the screen turns wide, and every link of
// the menu and the footer is 44 px high. On a computer a footer link is at least 24 px high (WCAG 2.2 SC 2.5.8). Any
// finding exits 1.
import { resolve } from "node:path";
import { chromium } from "playwright-core";
import { chromePath } from "./chrome.mjs";
import { serve } from "./serve-dist.mjs";

const { server, origin } = await serve(resolve(process.argv[2] ?? "dist"));
const browser = await chromium.launch({ executablePath: chromePath() });
const findings = [];
const expect = (holds, finding) => {
  if (!holds) findings.push(finding);
};

/** The links matching the selector that are lower than `least` px, by their words. */
const low = (page, selector, least) =>
  page
    .locator(selector)
    .evaluateAll(
      (all, px) =>
        all
          .filter((link) => link.getBoundingClientRect().height < px)
          .map((link) => link.textContent.trim()),
      least,
    );

try {
  const phone = await browser.newPage({ viewport: { width: 390, height: 844 }, hasTouch: true });
  phone.setDefaultTimeout(5000);
  await phone.goto(origin);
  const button = phone.locator(".menu-button");
  const menu = phone.locator("#menu");
  await button.tap();
  expect(await menu.isVisible(), "a tap on the button does not open the menu");
  for (const name of await low(phone, "#menu a, #site-nav a", 44)) {
    findings.push(`"${name}" is lower than 44 px on a phone`);
  }
  await button.tap();
  expect(await menu.isHidden(), "a second tap on the button does not close the menu");
  await button.press("Enter");
  expect(await menu.isVisible(), "Enter on the button does not open the menu");
  await phone.keyboard.press("Tab");
  await phone.keyboard.press("Escape");
  expect(await menu.isHidden(), "Escape does not close the menu");
  expect(
    await button.evaluate((node) => node === document.activeElement),
    "Escape does not give the button the focus back",
  );
  const targets = await menu
    .locator('a[href*="#"]')
    .evaluateAll((all) => all.map((link) => link.hash));
  expect(targets.length > 0, "the menu has no link to a section");
  for (const hash of targets) {
    await phone.goto(`${origin}/privacy`);
    await phone.goto(origin);
    await button.tap();
    await menu.locator(`a[href$="${hash}"]`).tap();
    await phone.waitForURL(`**/${hash}`);
    const inSight = await phone.locator(hash).evaluate((section) => {
      const box = section.getBoundingClientRect();
      const middle = Math.max(box.top, 0) + Math.min(box.height, innerHeight) / 2;
      const seen = document.elementFromPoint(innerWidth / 2, middle);
      return box.top < innerHeight / 2 && section.contains(seen);
    });
    expect(inSight, `the menu's link to ${hash} does not bring its section into sight`);
  }
  await phone.goto(`${origin}/privacy`);
  await phone.goto(origin);
  await button.tap();
  await phone.setViewportSize({ width: 1180, height: 820 });
  expect(
    await menu.isHidden(),
    "an open menu stays when the screen turns wide, without its button",
  );
  const computer = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await computer.goto(origin);
  for (const name of await low(computer, "#site-nav a", 24)) {
    findings.push(`"${name}" in the footer is lower than 24 px on a computer`);
  }
} finally {
  await browser.close();
  server.close();
}
for (const finding of findings) process.stdout.write(`menu: ${finding}\n`);
process.stdout.write(`the menu and the footer: ${findings.length} findings\n`);
process.exitCode = findings.length > 0 ? 1 : 0;
