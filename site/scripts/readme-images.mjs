// Remake docs/images/ from the built site: `corepack pnpm run readme-images` builds it, serves dist/ on a local port,
// takes each picture with headless Chrome (CHROME, or google-chrome on PATH) and writes it as WebP with the site's
// pinned sharp, which keeps no metadata. It also draws the README's logo on a light square for GitHub's dark theme.
import { execFile } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { extname, join } from "node:path";
import { promisify } from "node:util";
import sharp from "sharp";

const site = new URL("..", import.meta.url).pathname;
const dist = join(site, "dist");
const images = join(site, "..", "docs", "images");
const shots = [
  { file: "home.webp", path: "/", width: 1440, height: 724 },
  { file: "family-tree.webp", path: "/family-tree", width: 1440, height: 1300 },
  { file: "family-tree-ta-phone.webp", path: "/ta/family-tree", width: 390, height: 1180 },
];
const types = {
  ".html": "text/html",
  ".css": "text/css",
  ".svg": "image/svg+xml",
  ".woff2": "font/woff2",
};

// The host serves page.html at /page; this server does the same for the built files and nothing else.
const server = createServer((request, response) => {
  const path = new URL(request.url ?? "/", "http://localhost").pathname;
  const candidates = path === "/" ? ["index.html"] : [path.slice(1), `${path.slice(1)}.html`];
  for (const name of candidates) {
    try {
      const body = readFileSync(join(dist, name));
      response.writeHead(200, {
        "content-type": types[extname(name)] ?? "application/octet-stream",
      });
      response.end(body);
      return;
    } catch {
      // not this name; try the next one
    }
  }
  response.writeHead(404).end();
});
await new Promise((resolve) => server.listen(0, "localhost", resolve));
const { port } = server.address();

// Chrome runs asynchronously, so this process keeps serving the pages while it loads them.
const run = promisify(execFile);
mkdirSync(images, { recursive: true });
const profile = mkdtempSync(join(tmpdir(), "readme-images-"));
try {
  for (const shot of shots) {
    const png = join(profile, "shot.png");
    await run(
      process.env.CHROME ?? "google-chrome",
      [
        "--headless=new",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        "--no-first-run",
        "--disable-background-networking",
        "--disable-component-update",
        "--disable-sync",
        "--disable-extensions",
        "--virtual-time-budget=3000",
        `--user-data-dir=${join(profile, "chrome")}`,
        `--window-size=${shot.width},${shot.height}`,
        `--screenshot=${png}`,
        `http://localhost:${port}${shot.path}`,
      ],
      { timeout: 60_000 },
    );
    await sharp(png).webp({ quality: 80 }).toFile(join(images, shot.file));
    process.stdout.write(`docs/images/${shot.file}\n`);
  }
} finally {
  server.close();
  rmSync(profile, { recursive: true, force: true });
}

// The logo on a Sandalwood rounded square, so it reads on GitHub's dark theme too: logo.svg's own opening tag with a
// larger box, a 28-unit rounded square under the drawing, and the drawing moved 10 units in.
const logo = readFileSync(join(site, "public", "logo.svg"), "utf8");
const opening = logo.slice(0, logo.indexOf(">") + 1);
if (!opening.includes('viewBox="0 0 120 120"')) throw new Error("logo.svg is no longer 120 by 120");
const inner = logo.slice(opening.length, logo.lastIndexOf("</svg>")).trim();
writeFileSync(
  join(images, "readme-logo.svg"),
  `${opening.replace('viewBox="0 0 120 120"', 'viewBox="0 0 140 140"')}\n<rect width="140" height="140" rx="28" fill="#F7F2E9"/>\n<g transform="translate(10 10)">\n${inner}\n</g>\n</svg>\n`,
);
process.stdout.write("docs/images/readme-logo.svg\n");
