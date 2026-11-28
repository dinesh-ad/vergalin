# The site's design: palette, type, glass and logo

Date: 2026-11-28
Status: accepted

## Context

The site is being rebuilt in `site/` with Astro and Tailwind as static files, in English and Tamil, with a family
tree of the deceased ancestors. The design approved on the canvas must stay readable, pass WCAG 2.2 AA, and keep
today's content security policy, which allows no script and no inline style and only the site's own fonts.

## Decision

- **Palette**, defined once in `site/src/styles/global.css`: page Sandalwood `#F7F2E9`, card `#FFFCF6`, sand
  `#EFE6D6`, border `#D9CDB8`, text Ink `#231A15`, secondary text `#5A4A3E`, Temple red `#8A2B1E`, Kaveri green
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
  | Ink, secondary, Temple red | header glass with solid Ink behind it, the worst case | 10.61, 5.25, 5.34 |
  | Ink, secondary, Kaveri green, Temple red | the hero, at its darkest pixel behind each text, 390 to 1440 px wide | 10.08, 5.29, 4.53, 6.63 |
  | Kaveri green, Temple red (a ring's first letter) | card | 7.72, 8.39 |

  The hero row was measured in a browser: its gradients fade from three corners, so the ground differs at every
  point. The lowest is the 13 px Kaveri green eyebrow on a 390 px screen.
- **Type**, self-hosted WOFF2 subsets with their OFL licences beside them, made by `scripts/make-fonts.py`: Fraunces
  1.000 for headings (62,132 bytes, weights 400 to 700), Source Sans 3 3.052 for body text (50,372 bytes), and Noto
  Serif Tamil v2.004 for Tamil (27,012 bytes). Fraunces has its WONK and SOFT axes pinned to 0, with the upright h, m,
  n, s and & in its character map, so its leaning forms never show. The Latin subsets add the ē and ḷ of the name's
  transliteration. Source Sans 3 reserves the name "Source" for unmodified versions (its Reserved Font Name), so the
  subset is renamed "Vergalin Text".
- **The hero title** sets ROOTS with its two O's joined into one shape: two generations held in one line, with the
  logo's seeds. Screen readers hear the words "Of the roots." once, from a visually hidden copy.
- **Glass** only on the sticky header and the hero's logo card, never behind body text: the header is
  `rgb(247 242 233 / 0.82)` with `blur(16px) saturate(150%)` and a faint bottom border; the card is
  `rgb(255 252 246 / 0.55)` with `blur(22px) saturate(140%)`. Both are solid Sandalwood where `backdrop-filter` is not
  supported and under `prefers-reduced-transparency: reduce`. The hero ground is three soft radial gradients of the
  palette over Sandalwood, with no image.
- **No UI framework.** Astro 7.4.13 writes every framework integration's client runtime into the build, even when no
  component is hydrated (220 kB for React), so shadcn/ui's Card and buttonVariants are ported without React, with their
  classes unchanged. `scripts/check-built-site.py` fails on any script file, script element or inline style.
- **Addresses** keep today's form, without a trailing slash: `build.format: "file"` writes `privacy.html` and `ta.html`,
  which the host serves at `/privacy` and `/ta`.
- **The logo** is a tree on the Kaveri whose reflection is its roots: the family stands on what it grew from, and the
  river of Mettur runs between the two.

## Consequences

- A new colour pair is measured before it is used, and added to the table above.
- About 140 kB of fonts, each downloaded only for the characters it covers (`unicode-range`).
- A shadcn/ui component is added by porting it to Astro by hand, not with its CLI.
- The light theme is the only one. Headings of 44 px shrink to 32 px on narrow screens, so long Tamil words fit.
