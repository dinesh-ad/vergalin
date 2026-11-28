// The icons, drawn at build time from src/assets/icon.svg on an opaque Sandalwood ground.
import sharp from "sharp";
import icon from "../assets/icon.svg?raw";

const SANDALWOOD = "#f7f2e9";
const VIEWBOX = 120; // icon.svg is drawn in a 120 by 120 box

/** icon.svg as a size by size PNG, drawn at that size rather than scaled from another. */
export async function iconPng(size: number): Promise<Uint8Array<ArrayBuffer>> {
  const density = (72 * size) / VIEWBOX; // sharp draws an SVG at 72 dpi by default
  const png = await sharp(new TextEncoder().encode(icon), { density })
    .resize(size, size)
    .flatten({ background: SANDALWOOD })
    .png()
    .toBuffer();
  return new Uint8Array(png); // a copy on its own ArrayBuffer, as a Response body needs
}

/** One PNG in an ICO container: a 6-byte header and one 16-byte directory entry before it. */
export function ico(png: Uint8Array, size: number): Uint8Array<ArrayBuffer> {
  const out = new Uint8Array(22 + png.length);
  const view = new DataView(out.buffer);
  view.setUint16(2, 1, true); // type: icon
  view.setUint16(4, 1, true); // one image
  out[6] = size;
  out[7] = size;
  view.setUint16(10, 1, true); // colour planes
  view.setUint16(12, 32, true); // bits per pixel
  view.setUint32(14, png.length, true);
  view.setUint32(18, 22, true); // the PNG starts after the header and the entry
  out.set(png, 22);
  return out;
}

export { icon };
