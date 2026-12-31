// Drawing an SVG as a PNG, and one PNG as a favicon.ico, at build time; src/river/icons.ts holds the drawings.
import sharp from "sharp";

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
