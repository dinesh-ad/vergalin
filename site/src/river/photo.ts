// A photo cut from the left to the part that its bank ever shows, in each width a page asks for.

import { getImage } from "astro:assets";
import type { ImageMetadata } from "astro";

export const cut = (src: ImageMetadata, width: number, widths: number[]) =>
  getImage({
    src,
    width,
    height: src.height,
    widths,
    fit: "cover",
    position: "right",
    format: "webp",
  });
