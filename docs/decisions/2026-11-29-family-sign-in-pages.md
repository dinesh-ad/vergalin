# Family mode's sign-in pages and Sign out

Date: 2026-11-29
Status: accepted; the glass card, the first page's heading and the lines about `global.css` are superseded by
[The river design of the family site](2026-12-31-the-river-design-of-the-family-site.md)

## Context

A family mode build (`SITE_MODE=family`, [Two build settings for the tree](2026-11-29-tree-build-settings.md)) is
served behind a sign-in with Google. Before this change a visitor was sent straight to Google with no word of
explanation, signing out needed a typed address, and the family build looked exactly like the public site. The aim:
a short, warm, clear sign-in, phone first, with nothing changed in the public build.

## Decision

- **Five pages, in family mode only.** They live in `site/src/family/`, outside `src/pages/`, and
  `site/astro.config.mjs` adds them with Astro's `injectRoute` only when `SITE_MODE` is `family`. `global.css` tells
  Tailwind not to read that folder, and the header items use only classes the site already uses, so the public
  build is byte for byte the same as before (all 22 files and their sha256 compared with `main`'s build).

  | Page | Heading | Action | Quieter link |
  | --- | --- | --- | --- |
  | `/auth/sign-in` | Welcome to the Vergalin family site | Continue with Google, to `/auth/login` | Visit the public site, vergalin.com |
  | `/auth/not-allowed` | This Google account isn’t on the family list | Try another Google account, to `/auth/login` | none |
  | `/auth/sign-in-failed` | Signing in didn’t finish | Try again, to `/auth/login` | none |
  | `/auth/sign-out` | Sign out of the family site? | Sign out, a form sent by POST to `/auth/logout` | Stay signed in, to `/` |
  | `/auth/signed-out` | You’re signed out | Sign in again, to `/auth/sign-in` | none |

  Each page is one glass card over the home page's light, with the logo, the wordmark and the "Family" label, one
  heading, one or two short sentences, one action and at most one quieter link. They are noindex, English only, with
  no site nav (the visitor may not be signed in), no script and no comment. The card is the page's only glass
  element, so the glass rules hold ([The rich hero and glass](2026-11-29-the-rich-hero-and-glass.md), rule 1 now
  names it).
- **The wording** is the reviewer's, with three changes. The signed-out page says "If others use this device, also
  sign out of Google, then close this window.", because signing out of this site leaves the visitor signed in to
  Google itself. The sign-out page adds "You will need your Google account to sign in again." "Sign in again" goes to
  the welcome page, so whoever uses the device next first reads who the site is for.
- **Sign out is a POST, after a confirmation page.** web.dev asks for "a clear and consistently visible sign out
  button or link" and for a confirmation before signing out
  ([sign-out best practices](https://web.dev/articles/sign-out-best-practices), read 2026-11-29). OWASP: "Do not use
  GET requests for state changing operations."
  ([CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html),
  read 2026-11-29). So the Sign out link opens `/auth/sign-out`, whose one form posts to `/auth/logout`.
  `scripts/check-built-site.py` refuses any other form, on that page or any other.
- **Where Sign out and the label sit.** Sign out is the last item of the header's nav from 640 px up, at the top
  right, where NN/g found "many of the tools have migrated to the top-right corner of web pages"
  ([utility navigation](https://www.nngroup.com/articles/utility-navigation/), read 2026-11-29). On phones it is the
  last item of the footer's list of pages, which the header's Menu link opens, as for every other page. The "Family"
  label sits beside the wordmark from 640 px up and under it below, because the phone header had 8 px to spare at
  320 px. It is gold-brown words on cream in a gold outline, so its contrast does not depend on what scrolls under the
  header.
- **Google's button.** "Continue with Google" is one of the button texts Google's guidelines allow. The "G" is
  Google's own file from its sign-in assets (`signin-assets.zip`, sha256 `ba884069…c1da1`): the light, icon-only
  square at 4x, as a PNG. The repository's image check refuses its one text chunk ("Software: Figma"), so the file
  went through the strip command in CONTRIBUTING. That also dropped its resolution and colour-space chunks, which
  only restate the browser's default. Its pixel data is byte for byte Google's. The file is shown at its own 40 px
  size through a 20 px window, which shows the G alone. The button follows the guidelines' light theme: white,
  a `#747775` rule, `#1F1F1F` words, and 12, 10 and 12 px of space.
  - The guidelines say "The button font is Google Sans Medium."
    ([branding guidelines](https://developers.google.com/identity/branding-guidelines), read 2026-11-29). The button
    uses the site's own text font instead, because this repository adds no other web font (CONTRIBUTING,
    "Boundaries"). The maintainer judged the look on screenshots.
  - The bundle's SVG draws the current G with an HTML element and inline styles, which the site's policy
    (`style-src 'self'`) would block, so the PNG is used.
  - The guidelines say nothing about apps in testing. They are required for Google's app verification.
  - The file is Google's, under `LICENSES/LicenseRef-Google-Brand.txt`.
- **Headers.** `site/public/_headers` does not change, and nothing in it is needed for these pages. The family host
  sends, on every response:
  - the seven headers of `site/public/_headers`;
  - `X-Robots-Tag: noindex, nofollow`;
  - `Cache-Control: private, no-store`.

  On `/auth/sign-out` only, the policy allows the form to post to the site itself:

  `default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'`

  - **Why the host sends it, and the build does not.** The host's documentation (read 2026-11-29) says its
    header file does not apply to responses its own server code makes, and that two rules for one header are
    joined with a comma, which a browser reads as two policies that both apply.
  - **Why a policy in the page cannot do it.** A second policy cannot widen the first; each one added "can only
    further restrict the capabilities of the protected resource"
    ([CSP3, 8.1](https://www.w3.org/TR/CSP3/#multiple-policies), read 2026-11-29).
  - **Redirects stay inside the site.** `form-action` "restricts the URLs which can be used as the target of form
    submissions" ([MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/form-action),
    read 2026-11-29). MDN adds that browsers differ on whether it also covers a redirect after the post, so the
    answer to `/auth/logout` redirects only within the site.
- **What the family host does, by behaviour.**
  - **Without a session,** it serves the five `/auth/*` pages and the files they load: `/_astro/*`, `/fonts/*`,
    `/logo.svg` and the icons. Every other path sends the visitor to `/auth/sign-in`.
  - **The path asked for.** A static link cannot carry it, so the host keeps it itself: for example, a short-lived
    cookie that accepts only a path on this site. After sign-in it returns the visitor there.
  - **`/auth/login`** starts the sign-in with Google and asks Google to show its account chooser, so "Try another
    Google account" works.
  - **Refusals.** An account not on the family list goes to `/auth/not-allowed`. A cancelled or failed sign-in goes
    to `/auth/sign-in-failed`.
  - **Signing out.** `/auth/logout` accepts only a POST whose `Origin` is the site's own. It ends the session on the
    server, clears the cookie and redirects to `/auth/signed-out`. A GET of `/auth/logout` redirects to
    `/auth/sign-out`.
- **Accessibility, measured in Chromium, WebKit and Firefox.** Checked on the five pages, `/`, `/ta`,
  `/family-tree` and `/nope`, at 320, 390 and 1280 px:
  - nothing overflows its box and no page scrolls sideways;
  - every action on the sign-in pages is at least 44 px in both directions;
  - every link and the button draw the site's focus ring.

  The Sign out links are as tall as the other links in their lists, and they meet WCAG 2.5.8's spacing exception;
  the header's is "at least 24 by 24 CSS pixels" from 1280 px up
  ([Understanding 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html), read 2026-11-29).
  The lowest text contrast is 5.54:1 (the label), and the Google button's rule is 4.21:1 against the card.

## Consequences

- Family mode markup in `Page.astro` may use only classes the site already uses. `tests/test_build_settings.py`
  checks the header and footer, and the byte comparison with `main` remains the proof for a change there.
- A new sign-in page needs its route in the config, a row in the tests, and the family host's list of paths it
  serves without a session.
- The "G" file is replaced only from Google's own assets, and only through the strip command.
