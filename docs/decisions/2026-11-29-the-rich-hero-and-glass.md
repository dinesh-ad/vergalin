# The rich hero, the gold tree logo and the glass rules

Date: 2026-11-29
Status: superseded by
[The river design of the public site](2026-12-31-the-river-design.md) and, on the family site, by
[The river design of the family site](2026-12-31-the-river-design-of-the-family-site.md): no page shows it any more
Supersedes: the glass, light and logo lines, and the hero, header and place tag contrast rows, of
[The site's design](2026-11-28-the-site-design.md)

## Context

The maintainer approved a richer design on the canvas, "Rich hero and the gold tree logo": a glossy hero with layered
light and glass, and a new logo traced from the maintainer's own artwork. The glass must stay readable, light enough
for phones, and safe for visitors who turn transparency off or ask for more contrast. The content security policy stays
as it is: no script, no inline style, only the site's own files.

## Decision

- **The logo** is the maintainer's own artwork, traced by the reviewer with Potrace into sharp vector shapes, so every
  leaf, branch and root is exactly the drawing at any size. Its glossy shading is rebuilt with gradients and soft,
  blurred highlights clipped to the shapes. There are three files, used exactly as received:
  - `site/public/logo.svg`, with a deeper gold so the roots stay visible on light grounds;
  - `site/public/logo-on-dark.svg`, for the dark green band;
  - `site/src/assets/icon.svg`, a simpler tree on a dark green square for the browser tab.

  The only change is that each received file's C2PA provenance manifest is removed (its `<metadata>` element and
  namespace), because the file transfer added it. Headless Chrome renders each cleaned file at 400 px pixel for pixel
  like the received one. The favicon (32 px) is drawn from `icon.svg`. The Apple touch icon is `logo-on-dark.svg`,
  140 px tall, centred on an opaque 180 px square of `#0E3326`.
- **The wordmark** VERGALIN is set in Cinzel 2.000 Regular, which the reviewer named the free typeface closest to the
  Trajan-style capitals in the maintainer's picture. Details:
  - letter-spacing .16em; it is written "Vergalin" in the page and shown in capitals;
  - its licence (OFL) reserves the name "Cinzel Decorative", so the subset is renamed "Vergalin Wordmark", as the
    other faces are;
  - it is cut to the eight capitals the wordmark uses (A E G I L N R V, 2,116 bytes), from the font file at commit
    `dd598495` of its repository, which has no releases.

  The tagline OF THE ROOTS is Vergalin Text in gold `#D9AC5C`, letter-spacing .42em, between two fine gold lines.
- **The hero** follows the approved reference, in CSS and one inline decorative SVG:
  - layered radial light (peach upper left, sage and green right, warm centre); the green is softer below 768 px and
    again below 380 px, where the eyebrow's end reaches into it; a clay sphere at the lower left, thin
    white curves and soft light spots;
  - a Lora 700 title with a soft emboss, sized per language so it stays on one line and never overflows: 46 to 96 px
    in English, 44 to 84 px in Tamil;
  - a red gradient button with an inner highlight, a glow and an arrow, and a light pill button in green;
  - the large glass card holding `logo.svg`, with the place tag on its lower-right corner. The tag reads "Tamil Nadu"
    (the maintainer, 2026-11-28).

  The reference's red tops (`#B85A3C`, `#B9583B`) give their light text 4.31 and 4.35:1. The site starts both reds
  at `#A84A30` (5.33:1).
- **The "Our name" band** is the logo's dark green `#0E3326`, with a soft radial lift and blurred leaves behind. It
  shows the full lockup beside the name's explanation: `logo-on-dark.svg`, VERGALIN and OF THE ROOTS. The lockup sits
  above the explanation below 1024 px.
- **The glass rules.** Sources were read on 2026-11-28.
  1. **Floating layer only.** Glass is only on the floating layer: the header, the hero's card and its place tag,
     and in family mode the one card of each sign-in page
     ([Family mode's sign-in pages](2026-11-29-family-sign-in-pages.md)); never on a content section. Apple: "Liquid Glass forms a distinct functional layer for controls and navigation
     elements" and "Don’t use Liquid Glass in the content layer."
     ([Materials](https://developer.apple.com/design/human-interface-guidelines/materials)).
  2. **At most three glass elements** in any viewport. Apple: "Use Liquid Glass effects sparingly." NN/g:
     "Overall, glassmorphism is best when utilized sparingly to create an illusion of depth."
     ([Glassmorphism](https://www.nngroup.com/articles/glassmorphism/)).
     `scripts/check-built-site.py` fails a page with more than three.
  3. **Blur by width, never animated.** `backdrop-filter` is blur 24px and saturate 170% from 768 px up, and blur
     10px below. It is never animated, and always comes with the `-webkit-` prefix. web.dev: "backdrop-filter may harm
     performance. Test it before deploying." ([backdrop-filter](https://web.dev/articles/backdrop-filter)). MDN:
     "Since September 2024, this feature works across the latest devices and browser versions."
     ([backdrop-filter](https://developer.mozilla.org/en-US/docs/Web/CSS/backdrop-filter)). Can I use links the
     WebKit bug "to unprefix `-webkit-backdrop-filter`" ([CSS Backdrop Filter](https://caniuse.com/css-backdrop-filter)).
  4. **A solid fallback.** Glass becomes solid `#FFFCF6` with no blur:
     - where neither `backdrop-filter` nor its prefixed form is supported (`@supports not`);
     - under `prefers-reduced-transparency: reduce`;
     - under `prefers-contrast: more`, with a solid 1px `#D9CDB8` border.

     Sources:
     - MDN: the first "is used to detect if a user has enabled a setting on their device to reduce the transparent
       or translucent layer effects used on the device", and "This feature is not Baseline because it does not work
       in some of the most widely-used browsers." ([prefers-reduced-transparency](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-transparency));
     - MDN: the second has "been available across browsers since May 2022." ([prefers-contrast](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-contrast));
     - NN/g: "Increasing the contrast with Apple’s accessibility features replaces any glassmorphic component with a
       solid color."
  5. **Only short labels on glass**, each AA on the worst rendered ground at 390, 768 and 1440 px in both languages.
     NN/g: "One of the most significant issues with glassmorphism stems from text readability problems". WCAG asks
     for "a contrast ratio of at least 4.5:1", and "contrast is measured with respect to the specified background
     over which the text is rendered in normal usage."
     ([Understanding 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)). The glass's tint is
     at least .58 white, so the header's labels keep AA where it floats over the dark green band.
  6. **The look of the glass:** a bright rim (1.5px `rgba(255,255,255,.85)`), an inner top highlight, and one soft,
     large, low-opacity shadow. NN/g: "Gradients can also be applied to the fill of the component to mimic the
     reflection of light on actual glass."
  7. **Nothing the policy refuses.** Decorative layers are `aria-hidden`. There are no images, no scripts and no
     inline style attributes, and the content security policy is unchanged.
- **Contrast**, measured in Chrome on the rendered page. Each text is made transparent and scored against the worst
  pixel behind its own line boxes, in both languages: first at 390, 768 and 1440 px, then from 320 px (320, 390, 768
  and 1440 px, on 2026-11-29). The header is measured at up to nine scroll positions in the first run and at every
  300 px of scroll in the second, over the light, the dark band and the plain sections. The lowest ratio of each
  text, the lower of the two runs, measured from 320 px:

  | Text | Ground | Lowest ratio |
  |---|---|---|
  | Header links, other language, wordmark (Ink) | the glass, over the light and the dark band | 7.54, 10.81, 8.79 |
  | Header's Tamil line (`#4A3C32`) | the glass | 5.88 |
  | Current language (`#FFF6EE`) | its red pill | 5.71 |
  | The place tag (Ink) | the glass | 7.58 |
  | Hero eyebrow (Kaveri), title (Ink), paragraph (`#4A3C32`) | the light | 4.72, 10.53, 6.53 |
  | Red button (`#FFF6EE`), light button (Kaveri) | the buttons | 5.71, 5.04 |
  | Band eyebrow (`#E8D9B5`), heading and text (Sandalwood) | the dark green band | 7.64, 7.11, 7.02 |
  | Band wordmark (`#F3E9D6`), tagline (gold) | the dark green band | 8.27, 4.75 |

  The hero eyebrow's lowest is 4.72 in English and 5.00 in Tamil, both at 320 px; from 380 px up it is 4.87 or more.

- **Speed.** Chrome's mobile emulation at 390 px with 4x CPU throttling scrolls the home page top to bottom at a
  steady 60 frames a second in both languages, with or without the blur. No frame between the gesture's start and its
  end takes more than 20 ms, and no task takes 50 ms.

## Consequences

- A new glass element, a blur on another element, or text on glass needs this record's rules checked first; the
  built-site check counts the glass.
- The logo files are never redrawn or edited by hand: a new logo comes from the maintainer as new files.
- About 2 kB more of fonts, downloaded only by a page that shows the wordmark.
- `prefers-reduced-transparency` reaches only some visitors: Chrome reports it, Firefox only behind a preference, and
  the WebKit tested here not at all. Visitors whose browser does not report it still get the solid glass if they ask
  for more contrast.
