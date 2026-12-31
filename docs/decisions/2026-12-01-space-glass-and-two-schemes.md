# Comfortable space, refined glass, and light and dark

Date: 2026-12-01
Status: accepted; its look is superseded by
[The river design of the public site](2026-12-31-the-river-design.md) and, on the family site, by
[The river design of the family site](2026-12-31-the-river-design-of-the-family-site.md), which keep its rule that each
colour is written once with `light-dark()`, its scheme switch and its forms
Supersedes: in [The rich hero, the gold tree logo and the glass rules](2026-11-29-the-rich-hero-and-glass.md), glass
rules 4 and 6 and the line "The glass's tint is at least .58 white"; in
[Family mode's sign-in pages](2026-11-29-family-sign-in-pages.md), the line that the sign-out form is a family page's
only form. Every other glass rule stands.

## Context

The owner found the site fine but not elegant enough: it read like a compact mode. He asked for comfortable space, a
glass like the best web pages, and light and dark with a fluid switch. The site serves static files with no script;
the family site is the same build behind a host that signs relatives in and can rewrite each answer. Sources were read
on 2026-12-01, the reviewer's mockups were checked in the owner's Chrome, and the owner approved the look the same day,
with the switch in the footer on phones.

## Decision

### Space: one fluid type and space scale

- **One scale, from 320 to 1440 px**, after Utopia's calculators: type steps from 17 px at a ratio of 1.2 up to 19 px
  at 1.25, written as `--step--2` to `--step-5`, and space from the same 17 to 19 px base, `--space-3xs` to
  `--space-3xl`, with its one-up pairs (`--space-s-m` and the like) and one custom pair for the home page's sections
  (88 to 114 px). Utopia's calculator writes each as `clamp()`, for example
  `--step-0: clamp(1.125rem, 1.0739rem + 0.2273vw, 1.25rem);`, and its space calculator adds "/* One-up pairs */" such
  as `--space-s-m` ([type](https://utopia.fyi/type/calculator), [space](https://utopia.fyi/space/calculator),
  [Painting with a fluid space palette](https://utopia.fyi/blog/painting-with-a-fluid-space-palette)).
- **Body text** is step 0 (17 px on phones, 19 px from 1440 px), line height 1.6, running text at most 65ch; headings
  1.1 to 1.2 with balanced lines. Badges alone use step -2; years and small print step -1.
- **Zoom.** Every step's largest size is at most 2.5 times its smallest. Maxwell Barvian: "The maximum value must be
  less than or equal to 2.5 times the minimum value." and then "the text will always pass WCAG SC 1.4.4, at least on
  all modern browsers." ([Smashing Magazine](https://www.smashingmagazine.com/2023/11/addressing-accessibility-concerns-fluid-type/)).
  Utopia warns that "clamp can have a knock-on effect to the maximum font-size when the user explicitly sets a browser
  text zoom preference" ([Clamp](https://utopia.fyi/blog/clamp)), so 200 % text was checked in Chrome (below).
- **Before and after**, measured in Chrome on the made-up family build, in px at 390 and 1440 wide:

  | Page | Measure | Before | After |
  |---|---|---|---|
  | All | body text | 16 / 16 | 17.1 / 19 |
  | Home | section padding | 80 / 80 | 89.6 / 114 |
  | Home | lead paragraph | 19 / 22 | 20.6 / 23.8 |
  | Home | page gutter | 20 / 20 | 17.7 / 28 |
  | Tree | name on a card | 16.5 / 16.5 | 17.1 / 19 |
  | Tree | card padding, block and inline | 10, 12 / 10, 12 | 13, 13 / 14, 19 |
  | Tree | gap between cards | 8 / 8 | 13.4 / 19 |
  | Tree | page height | 5476 / 3061 | 6528 / 3936 |
  | Person | page height | 1717 / 1135 | 2119 / 1464 |

- **Phones keep a one-row header.** On phones the branches indent less and a card's inline padding is `--space-xs`,
  so no page scrolls sideways at 320 px; the all-open tree, which did at 359 px before this change, no longer does.

### Colour: light and dark from one set of tokens

- `:root` has `color-scheme: light dark`, and every colour token is written once with `light-dark()`. MDN: "It's been
  available across browsers since May 2024." and "the color-scheme must have a value of `light dark`"
  ([light-dark()](https://developer.mozilla.org/en-US/docs/Web/CSS/color_value/light-dark)). Every page also has
  `<meta name="color-scheme" content="light dark">`, so "the browser can adopt to the preferred scheme faster"
  ([web.dev, color-scheme](https://web.dev/articles/color-scheme)). The build writes each `light-dark()` as
  lightningcss's two variables for the older browsers its CSS target still serves; `color-scheme` switches them.
- **`[data-scheme=light]` and `[data-scheme=dark]`** on `<html>` set `color-scheme` to one scheme. web.dev's Baseline
  colour themes do the same: "If you build a theme toggle which updates the `data-scheme` attribute on the `<html>`
  element" ([Color themes with Baseline CSS features](https://web.dev/articles/baseline-in-action-color-theme)).
- **A warm dark palette**: deep ink `#16110E` for the page, `#211915` for paper, `#2B221C` for sand, never pure black;
  ink `#F2E8DA`; kaveri, temple, the tree's gold words and the gender colours retuned for dark. The "Our name" band keeps
  the logo's green and light words in both schemes. The red buttons keep `#A84A30` with `#FFF6EE` (5.33:1) in both.
- **The logo** follows the page's scheme: `logo.svg` in light and `logo-on-dark.svg` in dark, as two images with one
  hidden, since a `<picture>` media query would follow the device and not the family site's switch.
- **Contrast, from the tokens.** `tests/test_colour_contrast.py` reads the tokens and scores 150 pairs in both schemes:
  text 4.5:1 (WCAG 2.2 SC 1.4.3), and rings, meaning-carrying edges and the focus ring 3:1 (SC 1.4.11). It covers the
  decorative surfaces too: the hero's eyebrow, title and paragraph; the green band; the header's labels and the place
  tag on the glass's thinnest end over each ground; the red, light and teal buttons. It found three problems before
  this record: the band's words were dark on the green in dark; the header's Tamil line on the thinnest glass over the
  band was 4.41:1, so the glass's least opacity is now .64 (4.86:1); and the switch's thumb ring used the tree's
  decorative gold, so it uses the tree's gold words colour.
- **Links inside running text are underlined**, so they do not rely on colour (WCAG 2.2 SC 1.4.1; axe's
  `link-in-text-block` flagged the privacy page's links).

### Glass: refined, and still only the navigation layer

The glass rules a to f stand: glass only on the header, the hero's logo card and its place tag (and the sign-in pages'
card); at most three; blur by width, never animated; a solid fallback; only short labels; one look. Sources:

- NN/g: "glassmorphism is best when utilized sparingly to create an illusion of depth." and "One of the most
  significant issues with glassmorphism stems from text readability problems"
  ([Glassmorphism](https://www.nngroup.com/articles/glassmorphism/)).
- Apple: "Liquid Glass forms a distinct functional layer for controls and navigation elements", "Don’t use Liquid
  Glass in the content layer." and "Use Liquid Glass effects sparingly."
  ([Materials](https://developer.apple.com/design/human-interface-guidelines/materials)); "Liquid Glass applies to the
  topmost layer of the interface, where you define your navigation." and "avoid overcrowding or layering Liquid Glass
  elements on top of each other." ([Adopting Liquid Glass](https://developer.apple.com/documentation/technologyoverviews/adopting-liquid-glass)).
  So the switch's track on the header is a plain tint, never glass on glass.

What changes:

- **Rule 6, the look:** tinted by the scheme (warm white in light, warm ink `#211915` at .72 to .84 in dark, never
  white on dark), a hairline rim, a 1 px inner highlight and one soft shadow.
- **The header's extended backdrop**, after Josh W. Comeau: the blur sits on a layer twice the header's height,
  masked back to the header, so the header frosts the colour just below it. He writes "set that child element to be
  twice as large as its parent", "We need to trim it back to the size of the `<header>` parent element." and "you can
  also use the `mask-image` property on the child"
  ([Next-level frosted glass](https://www.joshwcomeau.com/css/backdrop-filter/)). MDN: mask-image "It's been available
  across browsers since December 2023." ([mask-image](https://developer.mozilla.org/en-US/docs/Web/CSS/mask-image)).
- **Content stays on paper.** Cards are solid paper with a hairline and a soft layered shadow; a quiet warm field of
  light sits behind every page so the glass has colour to frost.
- **Rule 4, the fallbacks**, last so they win, now four: no `backdrop-filter` support, `prefers-reduced-transparency:
  reduce`, `prefers-contrast: more` and `forced-colors: active` (MDN: "It's been available across browsers since
  September 2022."; [forced-colors](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/forced-colors)). Chrome
  added reduced transparency "From Chrome 118"
  ([Chrome for Developers](https://developer.chrome.com/blog/css-prefers-reduced-transparency)). The prompt expected
  Firefox to report it from version 156; Can I use's data, read on 2026-12-01, lists Firefox 113 to 164 as "Disabled by
  default" and Safari through 27.3 as "Not supported"
  ([Can I use](https://caniuse.com/mdn-css_at-rules_media_prefers-reduced-transparency)). So the fallback never depends
  on it: the solid glass also comes with more contrast and with forced colours.

### The switch: Device, Light, Dark, on the family site only

- **Three states.** Chrome's dark mode toggle guide describes them: "1. System (no stored value): The UI follows the
  system color scheme. Ideally this should be the default.", then Light and Dark "regardless of the system color
  scheme", and "In all cases, the UI MUST support reverting or setting the color scheme to system."
  ([Dark mode toggle](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-components/dark-mode-toggle)).
  The same guide says "Prefer displaying two states in space-constrained toggles, such as persistent toggles in the
  site chrome" and that a control in "a separate settings surface ... MAY expose all three states explicitly". The
  site keeps three, as the owner asked: there is no settings page to hold them, and two states would hide the way back
  to Device, which the guide requires. The control is a small segmented one with an icon and a word for each state
  (the words visible from 1280 px in the header and always in the footer and on the sign-in pages).
- **No script.** The guide keeps the choice in `localStorage` and applies it with an inline script; the site has no
  script, so the switch is a form. Each button posts to the host's `/prefs/theme` with `scheme` and `back`, the page's
  own address. The host checks that the post comes from this site, checks `back` with the sign-in return-path rules,
  keeps the choice in a `__Host-` cookie for a year (Device clears it), and answers 303 back to the page. On every page
  it serves, it sets `data-scheme` on `<html>`, the color-scheme meta and `aria-pressed` on the buttons, so the first
  paint is already in the right scheme and there is no flash.
- **The fluid change.** `@view-transition { navigation: auto; }` gives the page after the post a soft cross-fade, and
  the thumb's own `view-transition-name` lets it slide; both only under `prefers-reduced-motion: no-preference`.
  Chrome: "set the `navigation` descriptor to `auto` to enable view transitions for cross-document, same-origin
  navigations.", "Cross-document view transitions are limited to same-origin navigations only." and "The same-origin
  navigation cannot include any intermediate cross-origin redirects." It lists Chrome and Edge 126 and Safari 18.2
  ([Cross-document view transitions](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document));
  other browsers just change the page. The page does not mention POST; in Chrome 158 the post's same-origin 303 ran a
  transition (`pagereveal` with a `viewTransition`), though headless Chrome did not show one on every automated press,
  so it is checked by eye in a window.
- **Placement.** In the glass header beside Sign out from 640 px. On phones, the owner chose the footer, beside Sign
  out, with words and 44 px targets, so the header stays one row; a compact header switch was mocked up and set aside.
  On the sign-in pages, under the glass card, never on it.
- **Policy.** Every family page now holds a form, so the host sends `form-action 'self'` on every family page. The
  public site keeps `form-action 'none'` and holds no form: it follows the device only, since it serves static files
  and runs no code, and web.dev says to "initially adhere to the signal the browser sends through"
  prefers-color-scheme ([prefers-color-scheme](https://web.dev/articles/prefers-color-scheme)).
- **Reuse.** bejamas/ui's dark mode page uses an inline script, `localStorage` and a `.dark` class, which the policy
  refuses, so nothing was copied; only its trio of states with sun, moon and screen icons is echoed, with our own
  icons. One radius with derived steps gives consistent corners. No new dependency and no new font: Cinzel stays on the wordmark only (its subset has the wordmark's eight capitals).

### Polish

Page headings outside the hero get a crisp 1 px lift and no blur, which stayed sharp on phones; the hero's title keeps
its emboss. Hover and focus are short colour changes, never movement, and none when motion is reduced. The footer's
links are 44 px tall targets on phones and at least 24 px from 640 px (WCAG 2.2 SC 2.5.8), measured in Chrome.

## Checks, 2026-12-01

- **axe-core 4.14.1** (WCAG 2.2 A and AA tags and best practices), on eight family and five public pages, at 390 and
  1440 px, in light, dark, with reduced transparency emulated, and with the switch's cookie set against the device's
  scheme: 110 runs, no violation.
- **No sideways scroll** at 320 px or with 200 % text at 1280 px, in light and dark, after the fonts load (during the
  font swap the all-open tree was 336 px wide in one dark run, for a moment).
- **Targets**: every target at least 24 px, phone targets in the footer and the tree 44 px; the one smaller link is
  inside a sentence on the privacy page, which SC 2.5.8's inline exception covers.
- **No script** in either build (the built-site check), no console error and no failed load.
- **Lighthouse was not run**: its install was refused by the supply-chain rule that fails a dependency whose trust
  evidence went down (a release of its browser driver's `chromium-bidi`), and that rule was not loosened.

## Consequences

- A colour is added once, as `light-dark()`, and its pairs go into `tests/test_colour_contrast.py`.
- Sizes come from the scale; an ad-hoc pixel size needs a reason in the code.
- The family site's pages each hold the switch's forms; the built-site check allows them only in a family build, at
  most two per page, posted to `/prefs/theme`.
- The family host must answer `/prefs/theme`, mark each page from the cookie and send `form-action 'self'` before a
  family build with the switch is deployed.
