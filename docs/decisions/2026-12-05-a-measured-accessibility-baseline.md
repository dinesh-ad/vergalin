# A measured accessibility baseline

Date: 2026-12-05
Status: accepted; its Tamil skip link words and Tamil keyboard group are superseded by [An English site, with Tamil only for names and places](2026-12-05-an-english-site-with-tamil-names.md); the skip link's look and its place in `global.css` by
[The river design of the family site](2026-12-31-the-river-design-of-the-family-site.md)

## Context

Relatives, many of them older and on small phones, read this site. Until now nothing measured whether it is accessible:
`tests/test_colour_contrast.py` scores the colour tokens, not the pages. The site keeps its rule of no script on any
page, so every check runs outside the pages, on the built files and on the live site.

## Decision

- **axe-core in the runner's own Chrome, through playwright-core.**
  - `site/scripts/accessibility.mjs` serves the built folder as the host does, with `site/scripts/serve-dist.mjs`,
    which the README pictures share. It drives headless Chrome through `playwright-core` and runs axe-core through
    `@axe-core/playwright` on every page the build wrote.
  - Each page is checked in light and dark, at 1440 and 390 px, with the tags `wcag2a`, `wcag2aa`, `wcag21a`,
    `wcag21aa` and `wcag22aa`. axe-core has no `wcag22a` tag, as its tag table shows
    ([axe-core API](https://github.com/dequelabs/axe-core/blob/develop/doc/API.md), read 2026-12-05).
  - Any violation fails the check. No rule is disabled.
  - The Chrome is the one GitHub's Ubuntu 24.04 image already holds (Google Chrome 158.0.8127.88,
    [runner image](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md), read
    2026-12-05), or `CHROME` or `google-chrome` on PATH locally, as the README pictures already use it.
  - `playwright-core` downloads no browser and has no install script, so the site's `strictDepBuilds` stays on. The
    three packages are pinned exactly and were at least 7 days old:
    - `playwright-core` 1.65.1, released 2026-11-13, Apache-2.0;
    - `@axe-core/playwright` 4.14.1, released 2026-11-24, MPL-2.0;
    - `axe-core` 4.14.1, released 2026-11-16, MPL-2.0.
  - They are development tools. Nothing of them is shipped: the built-site check refuses any script file. The REUSE
    check reads only tracked files, and `node_modules` is not tracked.
  - Rejected: the `playwright` package and tools built on Puppeteer, such as pa11y and Lighthouse, because each
    downloads its own browser at install time.
- **The browser and playwright-core can drift apart.** Playwright warns about `executablePath`: "Playwright only
  works with the bundled Chromium, Firefox or WebKit, use at your own risk"
  ([BrowserType.launch](https://playwright.dev/docs/api/class-browsertype#browser-type-launch), read 2026-12-05).
  - Each run prints Chrome's and playwright-core's versions. It also prints the Chromium version playwright-core is
    built for, read from the package's own `browsers.json`: 159.0.8154.6 for 1.65.1. (The 1.65.0 release notes name
    158.0.8127.18, and 1.65.1 moved to 159.)
  - When Chrome's major version is ahead of that, the run prints a GitHub warning and goes on.
  - When Chrome does not start or connect, the run fails in one line that says what to do.
  - **The update step:** in `site/`, `corepack pnpm add -D --save-exact playwright-core@<version>`, choosing the newest
    release at least 7 days old whose Chromium is at least Chrome's major version. pnpm's `minimumReleaseAge` refuses a
    newer one. Then run the checks as `CONTRIBUTING.md` says.
- **Reflow at 320 px (WCAG 1.4.10).** At a 320 px viewport, in light and dark, no page scrolls sideways and no text
  sticks out of an element whose overflow is hidden or clipped.
  - Text hidden on purpose for screen readers (the `sr-only` pattern) is left out.
  - The two-dimensional exception covers "maps and diagrams", and scrolling must stay "only to the individual
    sections" ([Understanding 1.4.10](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html), read 2026-12-05).
  - The family tree is a vertical list that already reflows at 320 px, so it does not use the exception and has no
    scroll region of its own.
  - The check found that 60 of family mode's person pages cut off their "<Family> · generation N" badges at 320 px.
    Those badges now wrap.
- **Text at 200% (WCAG 1.4.4), chosen by the maintainer on 2026-12-05.** WCAG asks that text "can be scaled up to 200%
  using at least one text scaling mechanism supported by user agents"
  ([Understanding 1.4.4](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html), read 2026-12-05).
  - The type is fluid, `clamp(rem, rem + vw, rem)`. Zooming makes the viewport narrower in CSS px, so the vw part
    shrinks. At exactly 200%, text in such a scale cannot reach twice its size except where both sizes sit at the same
    end of the clamp.
  - On this site at 200%, body text reaches about 1.8x at 1440 px and the home page's title about 1.2x. Text reaches
    2x only at 320 px, where the clamp already sits at its smallest.
  - So the browser check zooms (a narrower viewport at a higher device scale) at Chrome's levels from 200% to its 500%
    maximum. Every heading and paragraph must reach twice its 100% size at some level. The output names, for each
    page, the level by which all text has doubled and the smallest ratio at 200%.
  - At 200%, from 1440 and 1280 px, no page scrolls sideways and no text is clipped. That is not checked from the
    390 px phone: 200% of 390 is 195 CSS px, narrower than the 320 px WCAG asks content to reflow to, and phones zoom
    by pinching, which keeps the layout.
  - `tests/test_type_scale.py` holds every type token to the rule "The maximum value must be less than or equal to 2.5
    times the minimum value", which makes text double by 500% ("Addressing Accessibility Concerns With Using Fluid
    Type", [Smashing Magazine](https://www.smashingmagazine.com/2023/11/addressing-accessibility-concerns-fluid-type/),
    November 2023, read 2026-12-05). The largest ratio today is step 5's, 1.37, so no token changed.
- **A skip link.** The first thing a keyboard reaches on every page is a link to `<main id="main">`, hidden until it has
  focus, then a red pill above the floating header. It is pure HTML and CSS: `.skip-link` in `global.css`, with
  colours that `tests/test_colour_contrast.py` already scores.
  - English: "Skip to content".
  - Tamil: உள்ளடக்கத்திற்குச் செல்ல, chosen by the maintainer on 2026-12-05. It has the same form as the site's
    மேலே செல்ல ("Back to top"). The other options:
    - Tamil Wikipedia's own link, உள்ளடக்கத்துக்குச் செல்;
    - WordPress's Tamil translations, உள்ளடக்கத்திற்கு செல்க (140 uses) and உள்ளடக்கத்திற்குச் செல்லவும் (2 uses)
      ([translate.wordpress.org](https://translate.wordpress.org/consistency/?search=Skip+to+content&set=ta%2Fdefault)).
    All were read 2026-12-05.
  - **Its contrast once focused (2026-12-05, after review).** The site fades every link's colours over 150 ms, so the
    link is red only some frames after it takes focus. Screenshots taken at once showed it transparent, and axe at
    rest never sees it, since it is hidden then. So after the first Tab the keyboard check polls, frame by frame,
    until the link's computed colours have not changed for 3 frames and nothing animates them (or 3 seconds pass,
    which fails). It then runs axe's `color-contrast` rule on that link alone. This runs in light and dark on every
    page and width the keyboard check visits.
  - The keyboard check presses Tab once, then Enter, then Tab, and requires focus inside main. Chrome moves the
    sequential focus navigation starting point to the link's target, so `main` needs no `tabindex`.
- **Family mode's person pages: every check on one of each kind, less on the rest (2026-12-05, after review).** The
  person pages share one template, and checking each of them in every scheme, width and zoom took most of the job:
  family mode took 203 s, of which axe on 60 person pages was the largest part.
  - Run with `--tree`, the tree file the build was made from, the checker reads the people in the file's order (each
    family's root, then a partner, then the children). It gives each person the first kind that fits: creator,
    unnamed, former partner, deceased (not living), living.
  - The first person of each kind with a page in the build gets every check. In the made-up tree today:
    - the creator, p08;
    - an unnamed partner, p07;
    - a former partner with consent, p42 (one without consent has no page);
    - a deceased ancestor, a01;
    - a living person, p01.
  - Every other person page gets:
    - axe once, in light at 390 px;
    - reflow at 320 px, so a long name or family that clips is still found on every page;
    - the keyboard check.
  - The picks come from the tree file, never from a list, and a kind with no page fails the run. So a changed tree
    cannot quietly shrink what is checked.
- **The live site after every deploy.** A fourth job of the deploy workflow, with read access only and no secret, runs
  `scripts/check-live-site.py` on the attested files.
  - Every built page must answer 200 (redirects are not followed), with exactly the built bytes, no `<script>`, and the
    seven headers `scripts/check-headers.py` requires, the policy directive by directive. The 404 page is fetched at
    an address that does not exist.
  - The host gives no figure for how long a deploy takes to reach every location, only that it "take[s] time", so the
    whole check tries 10 times, 30 seconds apart. A page counts only when it holds the built bytes, so the check never
    passes on the previous deploy.
- **What this cannot find.** axe-core says it finds "on average 57% of WCAG issues automatically", and returns
  "incomplete" where "manual review is needed" (`axe-core` 4.14.1 README). Those are not failures here. No tool here
  judges whether:
  - alt text and link words make sense;
  - the reading and focus order follow the meaning;
  - headings describe their sections;
  - the Tamil reads naturally to a screen reader.
  **Once a year a person tests the site with a screen reader** (TalkBack on Android and VoiceOver on iOS, the
  relatives' phones, and NVDA on a desktop), in English and Tamil, and once a year an older relative also uses the
  site while the owner watches. What they find goes in a new decision record.
  **A person also does a 10-minute check after any big design change or a new kind of page:**
  - tab through it with a keyboard;
  - zoom a phone to 200%;
  - listen to one page with the phone's screen reader.

  GOV.UK's engineering guidance asks the same: "Test your service with assistive technologies throughout
  development, especially when you introduce a significant feature or make any major change"
  ([The GDS Way, accessibility](https://gds-way.digital.cabinet-office.gov.uk/manuals/accessibility.html), read
  2026-12-05).

## Consequences

- CI's Accessibility job, behind the Gate summary, runs the checker's own tests, the public build and family mode on the
  made-up tree. Measured locally:
  - the checker's tests, 53 s;
  - the public build, 19 s;
  - family mode, 203 s with every check on all 73 pages, 60 of them person pages; 79 s with the person pages
    sampled as above; 120 s once the keyboard check also runs in dark and checks the focused link's contrast.
  - The whole job's steps, timed the same way before and after both changes: 287 s, then 272 s. The checker's own
    tests went from 61 to 122 s with the new cases.
- Family mode's view is the creator's. Each viewer's own blocks are `hidden` in the build, so they are not checked.
- The public stylesheet gains the `.skip-link` rules only. `site/scripts/` is no longer a Tailwind source, so the
  checker's words never become classes.

## Faster (2026-12-05, VG-19)

The Accessibility job took 7m46s on GitHub; most of it repeated the same template. It now:

- **Runs only what a pull request touches.** The job's first step reads `git diff --name-only HEAD^1 HEAD`. A pull
  request's checkout is GitHub's merge commit ("`GITHUB_SHA` for this event is the last merge commit of the pull
  request merge branch", [events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)),
  so its first parent is the base, and the checkout fetches two commits.
  - The browser work runs when the change touches `site/`, the tree fixtures, the checker's tests, `.nvmrc` (the Node
    that builds and checks) or `ci.yml`.
  - The checker's own tests run when it touches the checker, `site/package.json`, its lockfile (a bump of axe or
    playwright-core), `.nvmrc`, `.python-version` (the Python that runs them), `tests/conftest.py` (the guard they run
    under), `pyproject.toml` or `uv.lock`.
  - Otherwise the steps skip and the job passes. A push to main runs everything.
- **Stops opening the other person pages.** Only the first person page of each kind is opened. No check without a
  browser covers data-dependent clipping, so a long name that clips on another person page is no longer found; the
  badges that clipped now wrap.
- **Checks the skip link by keyboard once per group.** The keyboard and contrast check runs once per language and
  layout: the first page of each group sharing the language, the link's markup and the element after it. Every page
  is still read from its HTML for the link being first and one `<main id="main">`.
- **Runs axe faster.** axe is asked for `resultTypes: ["violations"]` and runs in legacy mode, which keeps the run in
  the page instead of finishing it in a second blank page. Legacy mode gives up only cross-origin frames, and no page
  here can load a frame.
  - Each option was measured on its own. `resultTypes` alone saved nothing; on top of legacy mode it saved 7% (family
    mode) and 5% (public site).
  - Together they took family mode from 51.4 s to 39.7 s on this machine.
- **Sizes the pool to the machine.** The pool is `os.availableParallelism()`, at most 8. Measured here with pools of 2,
  4 and 8, family mode took 53.6 s, 39.6 s and 37.5 s. GitHub's runner has 4 CPUs.
- **Left out:** new tools (pytest-xdist, Playwright's test runner), larger paid runners, and splitting into parallel
  jobs, which spreads the same work rather than removing it.

Times on this machine, the job's steps as CI runs them:

| Step | Before | After |
|---|---|---|
| Public site | 23.5 s | 15.3 s |
| Family mode | 120.6 s | 37.3 s |
| Checker's tests | 122.2 s | 115.5 s, now run only when the checker changes |

GitHub's runner was 1.8 to 2.5 times slower than this machine, depending on the step. Measured on GitHub in #30's run
(job 145715137854):

| Pull request | Time on GitHub |
|---|---|
| Touches only the site | about 2 minutes 26 seconds (measured steps, without the checker's tests) |
| Touches the checker (as #30 did) | 6 minutes 3 seconds (measured) |
| Touches neither | a few seconds |
