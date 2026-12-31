# The site's design: palette, type, glass and logo

Date: 2026-11-28
Status: accepted; its glass, light and logo lines, and its hero, header and place tag contrast rows, are superseded by
[The rich hero, the gold tree logo and the glass rules](2026-11-29-the-rich-hero-and-glass.md); its family tree card
and generation lines by [The family tree on phones](2026-11-29-the-family-tree-on-phones.md); its role words by
[Genealogy, the creator and the locked hearts](2026-12-02-genealogy-creator-and-locked-hearts.md); its home page tree preview, on the public site, by [A general public site](2026-12-05-a-general-public-site.md); its two languages by [An English site, with Tamil only for names and places](2026-12-05-an-english-site-with-tamil-names.md); its look by
[The river design of the public site](2026-12-31-the-river-design.md) and, on the family site, by
[The river design of the family site](2026-12-31-the-river-design-of-the-family-site.md)

## Context

The site is being rebuilt in `site/` with Astro and Tailwind as static files, in English and Tamil, with a family
tree of the deceased ancestors. The design approved on the canvas must stay readable, pass WCAG 2.2 AA, and keep
today's content security policy, which allows no script and no inline style and only the site's own fonts.

## Decision

- **Palette**, defined once in `site/src/styles/global.css`: page Sandalwood `#F7F2E9`, card `#FFFCF6`, sand
  `#EFE6D6`, border `#D9CDB8`, text Ink `#231A15`, secondary text `#5A4A3E`, the hero's paragraph `#4A3C32`, Temple
  red `#8A2B1E`, Kaveri green
  `#1E5A57`, the eyebrow on the green band `#E8D9B5`, and Turmeric `#B5791C` for lines and the logo only, never text
  (3.29:1). Family tree cards: man `#E3EEEC` with a Kaveri green edge and ring, woman `#F6E6E2` with a Temple red edge
  and ring, and the person's own role on every card (husband, wife, son or daughter), so gender is never told by
  colour alone (WCAG 1.4.1).
- **Generations** are counted from the earliest known ancestors, First generation onward, as descendant genealogies
  number them, because the site is for the whole family, and a word that counts from one person is true only for
  that person.
- **The footer** says the family celebrates the harvest, the new year and the festivals of everyone around it, and
  names no single faith's festivals.
- **Contrast**, by WCAG's relative luminance. Every text pair passes AA (4.5:1):

  | Text | Ground | Ratio |
  |---|---|---|
  | Ink | Sandalwood, card, sand, man card, woman card | 13.79 to 16.67 |
  | Secondary | Sandalwood, card, sand, man card, woman card | 6.83 to 8.26 |
  | Temple red | Sandalwood, card | 7.70, 8.39 |
  | Kaveri green | Sandalwood, sand | 7.09, 6.39 |
  | Sandalwood | Kaveri green (band, button), Temple red (button, language) | 7.09, 7.70 |
  | `#E8D9B5` | Kaveri green band | 5.66 |
  | Kaveri green, Temple red (a ring's first letter) | card | 7.72, 8.39 |
  | Hero: eyebrow, title, paragraph `#4A3C32`, Tamil line, outline button | the coloured light, at the darkest pixel behind each | 5.50, 11.02, 6.52, 5.29, 5.47 |
  | Header: links, other language, wordmark, its Tamil line | the glass, scrolled over the light | 12.23, 10.09, 12.12, 6.00 |
  | The place tag | the glass, over the light | 14.64 |

  The hero, header and tag rows were measured in a browser, at 390, 768 and 1440 px in both languages, with the header
  at three scroll positions: the light differs at every point, so each text is scored on the darkest pixel behind it.
- **Type**, self-hosted WOFF2 subsets with their OFL licences beside them, made by `scripts/make-fonts.py`, weights 400
  to 700: Lora 3.021 for headings at 600 (36,260 bytes), Source Sans 3 3.052 for body text (48,608 bytes), and Noto
  Serif Tamil v2.004 for Tamil (27,012 bytes). Lora was the maintainer's choice: a smooth serif with gentle,
  calligraphic curves and no sharp wedge serifs. Lora and Source Sans 3 reserve their names for unmodified versions
  (their Reserved Font Names), so the subsets are renamed "Vergalin Heading" and "Vergalin Text". The Latin subsets add
  the ē and ḷ of the name's transliteration; Lora has no ḷ, which the site writes only in body text.
- **Glass**, one class on exactly three things: the floating header (12 px from the top, 24 px from the sides on wide
  screens and 12 px on phones, 20 px radius), the hero's logo card (32 px radius) and a place tag over that card's
  bottom-right corner (14 px radius, hidden below 640 px). It is `rgb(255 252 246 / 0.52)` with `blur(22px) saturate(160%)`,
  prefixed for Safari before 18, a white edge and a soft shadow; it is solid card colour where `backdrop-filter` is not
  supported and under `prefers-reduced-transparency: reduce`. No body text sits on glass except the header and the tag.
- **The light** the glass needs is three blurred circles of the palette behind the hero, clipped by it: Kaveri green
  off the top right, Turmeric off the bottom left, and Temple red near the middle, at 520, 420 and 300 px from 1024 px
  wide, smaller and further off the edges below that, so the hero's text keeps AA on phones. No image.
- **No UI framework.** Astro 7.4.13 writes every framework integration's client runtime into the build, even when no
  component is hydrated (220 kB for React), so shadcn/ui's Card and buttonVariants are ported without React, with their
  classes unchanged. `scripts/check-built-site.py` fails on any script file, script element or inline style.
- **Addresses** keep today's form, without a trailing slash: `build.format: "file"` writes `privacy.html` and `ta.html`,
  which the host serves at `/privacy` and `/ta`.
- **The logo** is a tree on the Kaveri whose reflection is its roots: the family stands on what it grew from, and the
  river of Mettur runs between the two.

## Consequences

- A new colour pair is measured before it is used, and added to the table above.
- About 112 kB of fonts, each downloaded only for the characters it covers (`unicode-range`).
- A shadcn/ui component is added by porting it to Astro by hand, not with its CLI.
- The light theme is the only one. Headings of 44 px shrink to 32 px on narrow screens, so long Tamil words fit.
