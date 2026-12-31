# The river design of the family site

Date: 2026-12-31
Status: accepted
Supersedes, for the family site, so that nothing uses them any more: the palette, type, glass and logo of
[The site's design](2026-11-28-the-site-design.md); the hero, the logo and the glass of
[The rich hero, the gold tree logo and the glass rules](2026-11-29-the-rich-hero-and-glass.md); the space, the glass, the
colours and the switch's place on phones of
[Comfortable space, refined glass, and light and dark](2026-12-01-space-glass-and-two-schemes.md); the glass card and the
first heading of [Family mode's sign-in pages](2026-11-29-family-sign-in-pages.md); how rows, branches, the family bar,
the numbers and the list of everyone look in
[Family mode's tree](2026-11-30-family-mode-tree-and-person-pages.md); the two looks by alias of
[The river design of the public site](2026-12-31-the-river-design.md).

## Context

The public site has its river since the same day, and a relative who signed in still landed in the older look. The
maintainer chose the second of the drawn versions, with the peacock's feathers, after a review that asked for one thing
above all: a visitor sees at once who belongs to whom. The look must be easy to take back, and the public site must not
change by a byte.

## Decision

- **One look, one frame.** Both sites use `site/src/river/`: frame, home page, stylesheet, name, icons, fonts and quiet
  pages. The shared frame and home page have slots whose own content is the public page's. `site/src/family/Page.astro`
  and `Home.astro` fill them with what the family site has more: the label "Family", the way around, Sign out, the scheme
  switch, the welcome and the small tree. Nothing in `river/` imports from `family/`.
- **The tree.** A river comes down each family's page, and a side stream leaves it for each child of the couple on the
  creator's line, and for nobody else: a stream to a partner would say something wrong. Over each group stands whose
  children they are, "Children of Example Cedar and Example Dahlia", read from the children's own records; with one
  recorded parent, one name. An opened branch has the heading and no stream.
- **A person's leaf** says man, woman or not recorded by colour and by its edge: one line, two lines, dashed. Someone
  unnamed has a leaf without a letter, since nobody unnamed is given a name.
- **"How you are related"** is an ordered list for each viewer, a person a step. It follows the route that the line above
  it takes (`kinship.ts`), so the two never disagree. It stands from two steps on, and never where the line names no
  steps.
- **Everyone, in two pages.** `/people` lists each person once by name, the unnamed at the end; `/families` lists each
  family by generation. The relation to the viewer is not in the lists: for each of fifty viewers it would pass the
  cap of 1200 bytes a viewer. It is on each person's page.
- **"See in the tree"** leads to the person's own card in the family they were born into, or beside their partner. The
  card gets another ground, an outline and the word "Here". It leads to `/family-tree/all`, where every branch is open:
  a closed branch opens for a link in some browsers only.
- **The way around,** Tree, Everyone and You, stands once in each page: at the top from 64em, in a bar at the bottom below
  that. The page keeps room for the bar (`scroll-padding-bottom`), so nothing focused or linked to ends under it. Its
  mark glides between two pages where the browser can (a cross-document view transition), and not for someone who asked
  for less movement. Nothing else moves by itself.
- **A fixed scheme reaches everything.** The host fixes a scheme with `data-scheme` on `<html>`, which a media query
  cannot see. So the name and the peacock are two images each on this site, one shown by `family.css`, the other lazy and
  not loaded; the photos' dimming follows the same rule; every colour is a `light-dark()`.
- **Drawings are files.** The policy's `img-src 'self'` refuses a `data:` address, and the build turns a small file into
  one, so each drawing is asked for with `?no-inline`.
- **On paper** the bar goes and every branch is open, where the browser can (`::details-content`). A browser without
  popovers shows the menu as a list, with Sign out in it.
- **The sign-in pages** have the river and the dam behind one column of words. The Google button keeps Google's white
  ground, mark, letters and colours.
- **No Tailwind.** Both stylesheets are plain CSS, so `tailwindcss`, `@tailwindcss/vite`, `class-variance-authority` and
  `cn` went, with the copied components and the fonts Lora, Source Sans 3 and Cinzel. `sharp` stays: it makes the
  photos' sizes and the icons. Noto Serif Tamil stays for people's Tamil names, since Mukta Malar's file holds only the
  letters of the public pages.

## Consequences

- **To take it back,** revert the one commit: tree, pages, packages, tests and documents are then as before.
- A relative stays in one look from the public page through the sign-in to the tree.
- **What a first visit loads,** measured on 2026-12-31 in Chrome on the made-up tree, text packed, up to the first view:

  | Page | Before | Now, phone 390 px at 3x | Now, computer 1440 px |
  |---|---|---|---|
  | Sign in | 148 kB | 268 kB | 301 kB |
  | Tree | 182 kB | 164 kB | 164 kB |
  | A person | 177 kB | 158 kB | 158 kB |

  The sign-in page is heavier because of the photo of the dam; the fonts, the name and the stylesheet are then there for
  every page after it.
- A browser without popovers shows the phone menu's links as a list, and one without page transitions shows the mark in
  its new place at once.
- A family page has a new address, `/families`, which the host must serve behind the sign-in like `/people`.
- A change to `site/src/river/` now shows on both sites.

## Options left out

- **A second frame for the family site** would have kept two copies of the menu, the footer and the head.
- **The river's lines to every couple and branch** cross each other from three families on, and a stream to a partner
  reads as a child's.
- **A sticky row of the page's families** covered what a link led to; it is a quiet row under the key now.
- **`:target` inside a closed branch of `/family-tree`** depends on the browser; `/family-tree/all` does not.

## Sources

Read 2026-12-31:

- MDN: [view transitions](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API/Using),
  [the popover attribute](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/popover),
  [images and lazy loading](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/img),
  [forced colours](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/forced-colors)
- W3C: [focus not obscured](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html), with scroll padding
- Google: [the sign-in button](https://developers.google.com/identity/branding-guidelines)
- Vite: [assets and `?no-inline`](https://vite.dev/guide/assets.html)
- Astro: [slots with their own content](https://docs.astro.build/en/basics/astro-components/)
- That the hidden name is not loaded was seen in the requests of Chrome, not in another browser.
