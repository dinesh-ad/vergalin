// Remake docs/images/ from the built site: `corepack pnpm run readme-images` builds it, serves dist/ on a local port
// with serve-dist.mjs, takes each picture with headless Chrome (CHROME, or google-chrome on PATH) and writes it as WebP
// with the site's pinned sharp, which keeps no metadata. The README shows the name from site/src/river/art/ itself, one
// file per theme.
import { execFile } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";
import sharp from "sharp";
import { serve } from "./serve-dist.mjs";

const site = new URL("..", import.meta.url).pathname;
const dist = join(site, "dist");
const images = join(site, "..", "docs", "images");
// The public site shows no family tree, so its pictures are the home page's only.
const shots = [{ file: "home.webp", path: "/", width: 1440, height: 966 }];
const { server, origin } = await serve(dist);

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
        `${origin}${shot.path}`,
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
