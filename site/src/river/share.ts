// The card that a shared link shows in a chat: one picture for both sites, drawn at build time from the wide drawing's
// photo and lines and the name. Card.astro names it in a page's head; src/pages/share.jpg.ts writes the file.

import { srcDir } from "astro:config/server";
import { fileURLToPath } from "node:url";
import sharp from "sharp";
import wordmark from "./art/wordmark-on-dark.svg?raw";
import css from "./river.css?raw";
import { wide } from "./water";

export const share = {
  url: "https://vergalin.com/share.jpg",
  type: "image/jpeg",
  width: 1200,
  height: 630,
  alt: "The name Vergalin beside a river, and the Mettur Dam at dawn.",
};

/** A colour of the dark scheme, read from river.css, so that it stands once. */
function dark(name: string): string {
  const colour = new RegExp(
    `--color-${name}:\\s*light-dark\\([^,]+,\\s*(#[0-9a-f]{6})\\s*\\)`,
  ).exec(css)?.[1];
  if (colour === undefined) throw new Error(`river.css has no dark --color-${name}`);
  return colour;
}

/** The picture, as a JPEG. */
export async function shareJpeg(): Promise<Uint8Array<ArrayBuffer>> {
  const { width, height } = share;
  // The part of the wide drawing that the card shows, in the drawing's own units.
  const box = { x: -20, y: 165, width: 1340 };
  const scale = width / box.width;
  const page = dark("page");

  // The photo, from 480 pixels on, so the whole dam shows. It begins at 612 units, not at 600, where the page-coloured
  // shape over it begins: with the same edge a thin light seam shows beside the river. It is read from the disk, since
  // an import of the file itself would put the whole original into the build.
  const left = Math.round((612 - box.x) * scale);
  const photo = fileURLToPath(new URL("river/art/mettur-dam-at-dawn-toned.webp", srcDir));
  const dam = await sharp(photo)
    .resize({ height })
    .extract({ left: 480, top: 0, width: width - left, height })
    .toBuffer();

  const lines = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="${box.x} ${box.y} ${box.width} ${height / scale}"><path fill="${page}" fill-rule="evenodd" d="${wide.photo}"/><path fill="${dark("bank")}" d="${wide.bank}"/><path fill="${dark("flow")}" d="${wide.river}"/></svg>`;

  // The name, 430 pixels wide; its file is 500.1 units wide, and sharp draws one unit as a pixel at 72 dpi.
  const name = await sharp(new TextEncoder().encode(wordmark), { density: (72 * 430) / 500.1 })
    .resize({ width: 430 })
    .png()
    .toBuffer();

  const jpeg = await sharp({ create: { width, height, channels: 3, background: page } })
    .composite([
      { input: dam, left, top: 0 },
      { input: Buffer.from(lines), left: 0, top: 0 },
      { input: name, left: 60, top: 280 },
    ])
    .jpeg({ quality: 82, mozjpeg: true })
    .toBuffer();
  return new Uint8Array(jpeg);
}
