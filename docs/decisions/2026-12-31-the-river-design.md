# The river design of the public site

Date: 2026-12-31
Status: accepted; its "Two looks, chosen by alias", the second `publicDir` and the lines that the family site keeps the older
look are superseded by [The river design of the family site](2026-12-31-the-river-design-of-the-family-site.md)
Supersedes, for the public site only: the palette, type, glass and logo of
[The site's design](2026-11-28-the-site-design.md); the hero, the logo and the glass of
[The rich hero, the gold tree logo and the glass rules](2026-11-29-the-rich-hero-and-glass.md); the space, the glass and
the colours of [Comfortable space, refined glass, and light and dark](2026-12-01-space-glass-and-two-schemes.md); the
one place name of [An English site, with Tamil only for names and places](2026-12-05-an-english-site-with-tamil-names.md).
The family site keeps all of them.

## Context

The maintainer wanted the public site to show what the name says: vērkaḷin, of the roots. He chose a drawn design on
2026-12-31, for a phone (390 px) and a computer (1440 px), light and dark, with a new name drawn as one line of letters.
The family site gets its own change later, so until then the two builds of this repository look different, and the
family build must not change by a byte.

## Decision

- **The picture.** A river comes down between two banks and becomes roots, and the Tamil word stands free between the
  roots. The left bank holds the words, the right one the Mettur Dam at dawn. Below it: the land, a peacock, what the
  district is known for, and the way in for relatives.
- **Two looks, chosen by alias.** `@home`, `@page` and `@icons` in `astro.config.mjs` lead to `site/src/river/` in a
  public build and to the older files in a family build. No page or setting switches a look, and the words stand once, in
  `content/home.ts`, `i18n.ts` and the two quiet pages.
  - The public build has its own `publicDir`, `site/src/river/public/`, with its fonts only. The build copies `_headers`
    and `_redirects` from `site/public/`, which stays the family build's.
  - The look has one plain stylesheet, `river.css`, without Tailwind. `global.css` tells Tailwind not to read the folder,
    since a word there could become a class of the family's stylesheet.
- **One length, `--u`,** is one pixel of the drawing. The banks, the river, the photos, the Tamil word and the peacock
  are all sized in it, so they meet at every width.
  - From 64em the wide drawing is used, below it the phone's.
  - `--u` stops growing at a size in rem, not in px. With a limit in px the words of a visitor with 150% letters grew off
    their bank, light words on the light page.
  - Beyond the drawing's width the middle stands still and the banks run on to both sides.
- **The photos are `<img>`,** with the page's colour drawn over them as the bank's edge. The browser finds the first one
  at once, and each has its `srcset`. The first is not lazy, all others are.
- **The peacock** is the maintainer's drawing in four files, for wide and phone, light and dark. A visitor loads one, when
  it comes near. It is decoration with an empty `alt`; the line beside it is text.
- **The big Tamil word is decoration, `aria-hidden`.** It is about six times as wide as it is high and as wide as the
  roots leave room for, so it cannot double when zoomed. The same word stands in the text below, where it doubles. The
  accessibility check reads headings, paragraphs and list items, so it does not measure this word; the check stays as it
  is, and this record says so openly.
- **The menu on phones is a popover,** opened by a button with `popovertarget`, without a script. Escape closes it and the
  button gets the focus back. A tap on a link brings the visitor to the section and leaves the menu open at the top of
  the page, out of sight, since closing it would need a script. A browser without popovers shows the links as a list.
- **Fonts:** Arima 500 for headings, Mukta Malar 400, 500 and 600 for text, and Tiro Tamil, only the letters of the one
  word, for the name. All are OFL with no reserved name. Mukta Malar's usual figures are 505 units high beside capitals of
  630; its tabular figures are 630, so the site asks for `tabular-nums`. Its regular file holds only the Tamil letters
  the page uses; a new Tamil word may need the font made again, and a test says so.
- **The colours** are in `river.css`, once each for light and dark. The lowest pair of words and ground is a link on the
  soft bank, 4.67:1. The river is decoration with a strip of the page's colour on both sides.
- **One more place name.** The peacock's line names one place more, as a place only, by the maintainer's decision. It
  stands in that line and nowhere else ([invariants](../invariants.md)).

## Consequences

- **To take it back,** revert the one commit: every file is then as before, and the next deploy brings the old look.
- **The first view is heavier,** because its photo is no longer below the fold and the second one is near. Measured on
  2026-12-31 in Chrome, packed:

  | | Before scrolling | Whole page |
  |---|---|---|
  | Phone, 390 px at 3x: before, now | 158 kB, 416 kB | 498 kB, 473 kB |
  | Computer, 1440 px at 1x: before, now | 284 kB, 493 kB | 440 kB, 539 kB |
- A relative who signs in goes from the new look to the old one until the family site changes.
- A file for both sites that has to be copied as it is goes into both public folders, or into the build step that copies
  `_headers`.
- Shown no more on the public site: the small lines above the headings and the captions of the two dam photos.

## Options left out

- **`size-adjust` on a second face for the figures** needs no other file, but it makes their strokes a quarter heavier.
  The font's own tabular figures are as high as its capitals.
- **`<details>` for the menu** does not close with Escape and does not give the focus back.
- **SVG `<image>` with a clip path** hides the first photo from the browser's early search and has no `srcset`.
- **Moving the older fonts and logos** into the family's folder would have changed many paths for no gain today.

## Sources

Read 2026-12-31:

- MDN: [using the Popover API](https://developer.mozilla.org/en-US/docs/Web/API/Popover_API/Using),
  [the popover attribute](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/popover),
  [font-variant-numeric](https://developer.mozilla.org/en-US/docs/Web/CSS/font-variant-numeric)
- web.dev: [lazy loading of images](https://web.dev/articles/browser-level-image-lazy-loading)
- Astro: [publicDir](https://docs.astro.build/en/reference/configuration-reference/#publicdir)
- Tailwind: [which files it reads](https://tailwindcss.com/docs/detecting-classes-in-source-files)
- The fonts: [Arima](https://github.com/NDISCOVER/Arima-Font), [Mukta](https://github.com/EkType/Mukta),
  [Tiro Tamil](https://github.com/TiroTypeworks/Indigo)
- The figures' heights were measured in the font files themselves.
