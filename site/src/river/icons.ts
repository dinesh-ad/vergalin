// The public site's icons, drawn at build time: the V of the name (art/v.svg, and art/v-small.svg for 32 px and less) in
// the light words' colour on a tile of the dark bank, so it shows in a light and in a dark tab bar.
import { svgPng } from "../lib/icons";
import full from "./art/v.svg?raw";
import small from "./art/v-small.svg?raw";

const BOX = 512; // both V files are drawn in a 512 by 512 box

/** The V, `share` of the tile's size, centred on the tile; `radius` rounds the tile's corners. */
function tile(v: string, share: number, radius: number): string {
  const path = /\sd="([^"]+)"/.exec(v)?.[1];
  if (path === undefined) throw new Error("the V's file holds no path");
  const edge = (BOX * (1 - share)) / 2;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${BOX} ${BOX}"><rect width="${BOX}" height="${BOX}" rx="${radius}" fill="#073C46"/><path transform="translate(${edge} ${edge}) scale(${share})" fill="#FAF6EB" d="${path}"/></svg>\n`;
}

/** The browser tab's icon. */
export const icon = tile(small, 0.8, 96);

/** The tab's icon as a size by size PNG; its corners stay clear. */
export const iconPng = (size: number): Promise<Uint8Array<ArrayBuffer>> => svgPng(icon, BOX, size);

/** The Apple touch icon: the V, `logo` pixels tall, on a square with no corners cut, since the phone cuts them. */
export const touchIconPng = (size: number, logo: number): Promise<Uint8Array<ArrayBuffer>> =>
  svgPng(tile(full, logo / size, 0), BOX, size);
