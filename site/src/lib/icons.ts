// The icons, drawn at build time: the favicon from src/assets/icon.svg, and the Apple touch icon from
// public/logo-on-dark.svg centred on an opaque square of the logo's dark green.
import sharp from "sharp";
import logoOnDark from "../../public/logo-on-dark.svg?raw";
import icon from "../assets/icon.svg?raw";

const FOREST = "#0e3326";
const ICON_BOX = 64; // icon.svg is drawn in a 64 by 64 box
const LOGO_BOX = { width: 390, height: 400 }; // logo-on-dark.svg's viewBox

/** An SVG drawn at the given scale: sharp draws an SVG at 72 dpi by default. */
function draw(svg: string, scale: number): ReturnType<typeof sharp> {
  return sharp(new TextEncoder().encode(svg), { density: 72 * scale });
}

/** A copy on its own ArrayBuffer, as a Response body needs. */
const bytes = (data: Uint8Array): Uint8Array<ArrayBuffer> => new Uint8Array(data);

/** A square SVG, drawn in a box by box square, as a size by size PNG, drawn at that size rather than scaled. */
export async function svgPng(
  svg: string,
  box: number,
  size: number,
): Promise<Uint8Array<ArrayBuffer>> {
  return bytes(
    await draw(svg, size / box)
      .resize(size, size)
      .png()
      .toBuffer(),
  );
}

/** icon.svg as a size by size PNG; its corners stay clear. */
export const iconPng = (size: number): Promise<Uint8Array<ArrayBuffer>> =>
  svgPng(icon, ICON_BOX, size);

/** The Apple touch icon: logo-on-dark.svg, `logo` pixels tall, centred on an opaque size by size square. */
export async function touchIconPng(size: number, logo: number): Promise<Uint8Array<ArrayBuffer>> {
  const drawing = await draw(logoOnDark, logo / LOGO_BOX.height)
    .resize({ height: logo, fit: "contain", background: { r: 0, g: 0, b: 0, alpha: 0 } })
    .png()
    .toBuffer();
  const square = sharp({ create: { width: size, height: size, channels: 3, background: FOREST } });
  const png = await square
    .composite([{ input: drawing, gravity: "centre" }])
    .removeAlpha()
    .png()
    .toBuffer();
  return bytes(png);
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
