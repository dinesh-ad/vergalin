# Contributing to vergalin

The vergalin.com site: Astro pages in `site/`, built into plain files and served as static files. The rules for every repository are in
[engineering-practices](https://github.com/Vercroft/engineering-practices/blob/main/STANDARD.md); this file adds only
what is specific here. Pull requests come from collaborators only; issues are welcome.

## Commands

From the repository root, unless the command starts with `cd deploy` or `cd site`.

| To | Run |
|---|---|
| Install the Python tools | `uv sync --locked` |
| Install the git hooks | `uv run --locked pre-commit install` |
| Run every check | `uv run --locked pre-commit run --all-files` |
| Run the push checks | `uv run --locked pre-commit run --hook-stage pre-push --all-files` |
| Run the hooks as CI does | `SKIP=gitleaks uv run --locked pre-commit run --all-files --hook-stage manual` |
| Run the tests | `uv run --locked pytest` |
| Run one test | `uv run --locked pytest tests/test_check_headers.py::test_the_real_file_passes` |
| Lint, format and types | `uv run --locked ruff check`, `uv run --locked ruff format --check`, `uv run --locked mypy`, `uv run --locked pyrefly check` (ruff also runs one preview rule, UP052: a `@contextmanager` function returns `Generator`, not `Iterator`; the pinned mypy's stubs miss it. Pyrefly, a second type checker, reports an implicit `Any` that mypy does not, with `[tool.pyrefly]` as its translation of `[tool.mypy]`; it reads only its own `# pyrefly: ignore` comments, and a stale one fails) |
| Check the headers | `uv run --locked python -B scripts/check-headers.py` |
| Check the staged files for a full birth date | `uv run --locked python -B scripts/check-birth-dates.py files` |
| Check the staged files for family names | `uv run --locked python -B scripts/check-family-names.py files` |
| Strip a photo before adding it | `exiftool -all= -tagsFromFile @ -Orientation -overwrite_original <photo>` |
| Check images for metadata | `uv run --locked python -B scripts/check-photo-metadata.py <image>...` |
| Install the preview tool | `cd deploy && corepack pnpm install --frozen-lockfile` |
| Preview the built site with the host's routing, 404 page and headers | build it, then `cd deploy && corepack pnpm run preview`, and open http://localhost:8787 |
| Check the preview tool's ages | `cd deploy && corepack pnpm install --frozen-lockfile --lockfile-only` |
| Install the site's tools | `cd site && corepack pnpm install --frozen-lockfile` |
| Check the site's types and lint | `cd site && corepack pnpm run check` |
| Build the site | `cd site && corepack pnpm run build`, into `site/dist/` |
| Check the built site | `uv run --locked python -B scripts/check-built-site.py site/dist` |
| Preview the site without the host's headers | `cd site && corepack pnpm run preview`, then open http://localhost:4321 |
| Check every built page's accessibility | build it, then `cd site && corepack pnpm run accessibility dist` (needs Chrome; `CHROME` names another) |
| Check family mode's accessibility, on the made-up tree | `cd site && SITE_MODE=family TREE_DATA=../tests/fixtures/tree/family-mode.json corepack pnpm exec astro build --outDir .astro/family-dist && corepack pnpm run accessibility .astro/family-dist --tree ../tests/fixtures/tree/family-mode.json` |
| Check a built site's menu and footer, and family mode's bar, tap heights and fixed schemes | build it, then `cd site && corepack pnpm run menu dist` or, for family mode, `corepack pnpm run menu .astro/family-dist` (needs Chrome) |
| Run the accessibility checker's own tests | `uv run --locked pytest -q -m browser` (needs Chrome) |
| Move playwright-core to a release that supports a newer Chrome | `cd site && corepack pnpm add -D --save-exact playwright-core@<version>`, the newest release at least 7 days old whose Chromium (its `browsers.json`) is at least Chrome's major version; pnpm refuses a newer one; then run the three rows above |
| Check the live site against a build of what is deployed | `uv run --locked python -B scripts/check-live-site.py site/dist https://vergalin.com` (the deploy runs it after each deploy) |
| Remake the README's pictures in `docs/images/` | `cd site && corepack pnpm run readme-images` (needs Chrome; `CHROME` names another) |
| Check the Python lockfile's ages | `uv lock --check --refresh`; when it fails, `uv lock --refresh` mends the lockfile, and plain `uv lock` may not |
| Check the site's lockfile ages | `cd site && corepack pnpm install --frozen-lockfile --lockfile-only` |
| Remake the site's fonts | download the releases and the single font that `scripts/make-fonts.py` names, then `uv run --locked python -B scripts/make-fonts.py <Noto Serif Tamil zip> <Arima-Medium.ttf> <Mukta zip> <Indigo zip>` |

The hooks need `uv`, `gitleaks`, `lychee` and `exiftool` on PATH, libmagic for `reuse`, and Node 24 with corepack and
the site's tools installed for `Biome (site)`, which runs at commit when a file under `site/` changes; the preview needs
Node 24 with corepack too. Python is 3.14.10, as `.python-version` says; uv installs it on first use.

The family-names hooks read two lists outside the repository, one name per line, which the maintainer creates:
`~/.config/vergalin/family-names.txt`, every family name (it may be a link to a list kept for other records), and
`~/.config/vergalin/approved-ancestor-names.txt`, the deceased ancestors approved for the site (it may be empty).
Without them every commit is refused. They run only on a contributor's machine, at commit, at commit-msg and at
push, because CI has no lists ([why](docs/decisions/2026-11-28-family-names-only-approved-ancestors.md)).

CI runs on every pull request; its Accessibility job, behind `Gate summary`, runs the checks of the Accessibility section
below. The checks to pass are `Gate summary`, `Secret scan / Full history`, `Local links`,
`dependency-age`, `Analyze (actions)` and `files-and-credits`. The last is the
[shared check](https://github.com/Vercroft/.github/tree/main/check-files-and-credits) of file names, commits, the branch
name, the title and the description; a file it does not know goes into `.github/allowed-files.toml` with a reason.
`Gate summary` includes `OSV-Scanner`: known vulnerabilities in `uv.lock` and both
`pnpm-lock.yaml` files, scanned on a pull request only when it changes a lockfile, its exceptions or an OSV workflow and
on every push to `main`, with the scanner image pinned by digest, read-only and no SARIF upload. `OSV-Scanner weekly`
scans them every Monday, which is what finds advisories published later. Exceptions live in `osv-scanner.toml` next to
the lockfile, one entry per advisory, each with a reason and an expiry of at most 30 days.

A merge to main builds `site/` and deploys `site/dist/` through the Deploy workflow and the protected `production` environment; nothing is
deployed by hand. Every deployed file carries build provenance and an SBOM attestation. To check a live file, with gh
and cosign 2.4 or newer:

```sh
curl -fsSL -o page https://vergalin.com/privacy
digest=$(sha256sum page | cut -d' ' -f1)
for type in https://slsa.dev/provenance/v1 https://spdx.dev/Document/v2.3; do
  gh api "repos/dinesh-ad/vergalin/attestations/sha256:$digest" \
    --jq "[.attestations[].bundle | select(.dsseEnvelope.payload | @base64d | fromjson | .predicateType == \"$type\")][0]" \
    > bundle.json
  cosign verify-blob-attestation --new-bundle-format --bundle bundle.json \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com \
    --certificate-identity https://github.com/dinesh-ad/vergalin/.github/workflows/deploy.yml@refs/heads/main \
    --type "$type" page
done
```

## Map

| Path | Holds |
|---|---|
| `site/` | The site: Astro pages, components and styles in `src/`, `_headers` and the family site's own font in `public/`, built into `site/dist/` |
| `site/src/river/` | The look of both sites: the home page, frame, stylesheet and icons, the drawing's lines (`water.ts`), and in `public/` its fonts, the folder each build copies as it is ([record](docs/decisions/2026-12-31-the-river-design.md)) |
| `site/src/river/art/` | The maintainer's drawings: the name for light and dark grounds, its V for the icons (`v-small.svg` for 32 px and less), the peacock in four files, and the dam at dawn in the look's colours |
| `site/src/components/`, `site/src/lib/icons.ts` | The lines of sources and photo credits, the couple sign, and the PNG and ICO writers |
| `site/src/assets/mettur-dam-gates-open.webp` | A picture of the Mettur Dam with its gates open, supplied by the owner, 1935 px wide with no metadata |
| `site/src/assets/highlight-*.webp` | The district highlights' small photos from Wikimedia Commons, 320 px square with no metadata; each one's author and licence are in `REUSE.toml` and credited on the page |
| `site/scripts/readme-images.mjs`, `docs/images/` | Remakes the README's pictures from the built site; the pictures |
| `site/scripts/serve-dist.mjs` | Serves a built folder as the host does, with its `/*` headers; the pictures and the two browser checks use it |
| `site/scripts/chrome.mjs` | Where the browser checks find Chrome |
| `site/scripts/menu.mjs` | The check of the menu and the footer, by finger and keyboard, and on the family site of the bar, the tap heights and the fixed schemes |
| `site/scripts/accessibility.mjs`, `tests/test_accessibility.py` | The accessibility checks of every built page, and their tests (see Accessibility) |
| `scripts/check-live-site.py`, `tests/test_check_live_site.py` | The check of the live site after every deploy, and its tests |
| `tests/test_type_scale.py` | Every size of letters in both stylesheets still doubles by 500% zoom |
| `scripts/make-fonts.py`, `scripts/check-built-site.py` | Make the site's font subsets; check the built files |
| the `.jsonc` file at the root | The host's settings: files only, no script, the 404 page |
| `deploy/` | The tool that previews and uploads the site, pinned in `pnpm-lock.yaml`; the age and install-script rules in `pnpm-workspace.yaml` |
| `.github/workflows/deploy.yml` | The deploy: checks and SBOM, attestations, upload from `production`; `tests/test_deploy_workflow.py` keeps its triggers, secrets and pins |
| `scripts/check-headers.py` | The header check the `headers` hook runs |
| `scripts/check-family-names.py` | The family-names hooks; reads only the two lists above and prints where, never a name |
| `scripts/check-birth-dates.py`, `scripts/privacy_patterns.py` | Refuse a full birth date (see Boundaries), and the patterns they and the built-site check read; `tests/test_check_birth_dates.py` |
| `scripts/check-photo-metadata.py`, `tests/fixtures/photos/` | The photo check, and the stripped images its tests plant tags into |
| `tests/conftest.py` | The throwaway-repository guard every test runs under, with fake names lists |
| `scripts/check-suppressions.sh` | A copy of another project's file (see Boundaries) |
| `tests/` | The tests of the checks, the gate and the copy |
| `.gitleaks.toml` | The leak rules; its last link allowlist holds the hosts this site links to |
| `REUSE.toml`, `LICENSES/` | Each file's copyright and licence |
| `site/src/family/` | Family mode only: what its frame and home page add to the shared ones (`Page.astro`, `Home.astro`), the sign-in pages, the colour scheme switch (`SchemeSwitch.astro`), the tree, person and two Everyone pages with their model (`model.ts`), who is what to whom (`kinship.ts`) and the stylesheet ([record](docs/decisions/2026-12-31-the-river-design-of-the-family-site.md)); in `art/` the maintainer's two drawings for it, the peacock's feathers and the river |
| `site/src/river/river.css`, `site/src/family/family.css`, `tests/test_colour_contrast.py` | The colours (light and dark, with `light-dark()`) and sizes of both sites, and what only the family site has; the test that scores every colour pair in both schemes |
| `tests/fixtures/tree/`, `tests/fixtures/public-build.sha256` | The made-up trees the build tests use, who everyone is to each viewer (`viewers-kinship.txt`) and the creator's view before viewers (`creator-view.json`); the public build's manifest |
| `docs/decisions/` | Why each decision was made |
| `docs/invariants.md` | The rules family mode's tree must keep, each with its test |

## Family tree data

The public site shows no family, and this repository holds no tree of its own
([docs/decisions/2026-12-05-a-general-public-site.md](docs/decisions/2026-12-05-a-general-public-site.md)): family mode
builds from the tree file `TREE_DATA` names, kept with the family's private records, and the tests build the made-up
trees in `tests/fixtures/tree/`. A tree file holds `families`, in the order the page shows them. A family has an `id` (its
anchor), a `title`, an optional `note`, and a `root`: its earliest known person. Any person may have a `partner`
and `children`, oldest first, so each generation nests under the one before; `"birthOrder": true` on a parent says
the children's order is their birth order.

Years only: `born` and `died` are four figures or `null`, no field holds a day or a month, and no text holds a full date.

- **A person who has died** has `id`, `en`, `ta`, `gender` (`man` or `woman`), `born`, `died`, `approx` (the years
  are estimates, shown as "About") and `photo` (`null`, or `"<id>.jpg"`).
- **A living person** is `{"living": true}` and may add only: `line` (on the line down to the creator), `creator`
  (exactly one, who may also carry `en` and `ta`, and never `partner` or `children`), `family` (the count of their
  own living family, shown as a fold), `partner`, `children`, and `from` on a partner (the `id` of the family whose
  `line` child they are). Family mode adds the fields below.

### Partners

On the private family site the person concerned decides about a former partner of a living person, after a divorce or
separation: by default it shows their children only, and with their
consent a former partner appears as "Former partner". For people who have passed away, a marriage that ended may be
recorded as a plain fact if the family wants it.

## Build settings

The build reads two settings from the environment
([docs/decisions/2026-11-29-tree-build-settings.md](docs/decisions/2026-11-29-tree-build-settings.md)):

- `SITE_MODE`: `public`, the default and what this repository deploys, or `family`. Family mode shows living people's
  names and birth years (`en` and `born`), and anyone's Tamil name (`ta`) beside the English where the record has
  one, keeps a person with `"unnamed": true` a private card, shows a former partner
  (`"former": true`) only with `"consent": true`, and marks every page noindex. Any other value fails the build.
- `TREE_DATA`: the tree file to build, as a path from the folder the build runs in; family mode only, and required
  there. The public build reads no tree. A missing file fails the build.

Family mode also adds five sign-in pages under `/auth/` (sign in, not on the list, sign-in did not finish, sign out,
signed out), a "Family" label beside the name, the way around (Tree, Everyone, You), Sign out, and the colour scheme switch
(Device, Light, Dark): both in the header on a computer and in the menu on a phone, and the switch once on the sign-in
pages. Signing out is a form sent by POST from `/auth/sign-out`; the switch is a form on
every family page, sent by POST to `/prefs/theme` with the page's own address as `back`. The built-site check allows
these forms only in a family build. The host that serves a family build runs the sign-in itself: it serves those pages
without a session, accepts the sign-out and the switch only by POST from the site's own origin, keeps the chosen
scheme in a cookie and marks each page with it, and sends the headers that
[docs/decisions/2026-11-29-family-sign-in-pages.md](docs/decisions/2026-11-29-family-sign-in-pages.md) lists, with
`form-action 'self'` on every family page
([docs/decisions/2026-12-01-space-glass-and-two-schemes.md](docs/decisions/2026-12-01-space-glass-and-two-schemes.md)).
Both sites have one look, in `site/src/river/`. The `@home` and `@page` aliases in `astro.config.mjs` lead to its home page
and frame in a public build, and in a family build to the ones in `site/src/family/`, which fill the slots of the shared
ones. Nothing in `river/` may import from `family/`, so the switch and the family's styles never reach a public page
([docs/decisions/2026-12-31-the-river-design-of-the-family-site.md](docs/decisions/2026-12-31-the-river-design-of-the-family-site.md)).
Their words stand once, in `content/home.ts`, `i18n.ts`, `privacy.astro` and `404.astro`.

Family mode's tree has its own pages and components in `site/src/family/`
([docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md](docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md)):
the tree page, `/family-tree/all` with every branch open, `/people/<id>` per person, and everyone by name (`/people`) and by
family (`/families`); `astro.config.mjs` adds them in family mode. Its data needs, beyond the public format:

- an `id` on everyone, the living too: stable and never reused, since addresses use it. One person in two families,
  a child in one and a partner with `from` in another, carries one id in both;
- `"creator": true` on exactly one person, who never changes;
- `from` on any partner, any number of times. A family holding the creator or an ancestor is a section, and `from`
  on a partner is a join listed there; any other family opens as a branch under the first partner from it. The
  entry is born into its family and its `partner` joined it;
- `actualBorn` beside `born` where the actual birth year differs from the official one: cards show both, and the
  living's "turns N this year" comes from the actual year and the build's year, so a yearly build moves it on;
- `"childrenComplete": true` on an entry whose child list is complete; without it counts say "known";
- `gender` on a living person may be `"man"` or `"woman"`, or absent: absent shows the neutral colour, "not
  recorded". One person's two entries agree on it. Family mode colours and shapes each card by it (the addendum of
  the decision record above).

Every relative sees the tree from their own place
([docs/decisions/2026-12-02-every-relative-sees-the-tree-from-their-own-place.md](docs/decisions/2026-12-02-every-relative-sees-the-tree-from-their-own-place.md)).
One build holds every viewpoint, and the host that serves it picks, by three marks on elements that are never inside one
another:

- `data-for-viewer="<id>"`: for that living person only, and `hidden` in the build. The host shows the signed-in
  viewer's, without `hidden`, and removes everyone else's.
- `data-for-viewer=""`: the creator's view, shown in the build. The host keeps it for someone not linked to a person in
  the tree and removes it for a linked viewer.
- `data-not-for-viewer="<id>"`: for everyone but that person, shown in the build. The host removes it for that viewer.

Anything in family mode that depends on who is looking uses them (`You.astro`, `ToViewer.astro`, `OwnWords.astro`,
`ViewerWelcome.astro`); no mark goes on a sign-in page. A change to the words changes `viewers-kinship.txt` by hand, from the drawn tree.

Family mode's stylesheet, `site/src/family/family.css`, is plain CSS and comes after `river.css`; its exceptions stand in one
block at the end, since the linter refuses a rule that a later, weaker one follows. A drawing is loaded as a file with
`?no-inline`: the policy refuses the `data:` address that the build makes of a small one. Whatever follows the scheme uses
`light-dark()` or `data-scheme` too, never `prefers-color-scheme` alone, since the switch may fix the other one. The rules and their tests: [docs/invariants.md](docs/invariants.md).

`tests/test_family_tree.py` keeps the made-up trees to years only. The build tests, which the
default pytest run leaves out and CI's Site job runs, are `uv run --locked pytest -q -m build`:
`tests/test_build_settings.py` builds a made-up tree in both modes, and `tests/test_public_build.py` checks the default
public build byte for byte against `tests/fixtures/public-build.sha256`. The browser tests, which the default run also
leaves out and CI's Accessibility job runs, are `uv run --locked pytest -q -m browser`. A deliberate change to the public site
regenerates that manifest in the same pull request: `uv run --locked python -B tests/test_public_build.py --write`.

## Accessibility

Every built page is checked in Chrome, in light and dark, at a desktop and a phone width
([decision](docs/decisions/2026-12-05-a-measured-accessibility-baseline.md), rules in [docs/invariants.md](docs/invariants.md)):
axe-core's WCAG 2.0, 2.1 and 2.2 A and AA rules, reflow at 320 px, text at 200% that still doubles by 500% zoom, and
the skip link, whose focused colours must pass axe's color-contrast rule in light and dark once their 150 ms fade
has stopped. Family mode's person pages share one template, so with `--tree` (the tree file the build was made from)
the first person page of each kind in that file (creator, unnamed, former partner, deceased, living) gets every check
and the others are not opened; a kind with no page fails. Every page is read from its HTML for the skip link being
first and one `<main id="main">`; the keyboard and contrast check runs in the browser on the first page of each
language and layout. In CI the Accessibility job's first step reads the pull request's changed files: the browser
work runs only when they touch `site/`, the tree fixtures, the checker's tests, `.nvmrc` or `ci.yml`, and the
checker's own tests only when they touch the checker, its packages, `.nvmrc`, `.python-version`, the test guard
(`tests/conftest.py`) or the pytest settings; a push to main runs everything. A
finding names the page, the rule, the element and, for axe, its help page. The browser is the Chrome
already installed (GitHub's runner has one), driven by `playwright-core` with no browser download; each run prints both
versions and warns when Chrome is ahead of the Chromium playwright-core is built for. When Chrome will not start, move
playwright-core as the Commands table says. No axe rule is disabled; one disabled later is named in the checker, its
commit and its pull request, with the reason. A person still tests the site with a screen reader once a year, with an
older relative using it while the owner watches, and does a 10-minute check after any big design change or a new
kind of page (keyboard, a phone at 200% zoom, one page with the phone's screen reader), since axe-core finds "on
average 57% of WCAG issues" (its README).

## Boundaries

- Never add a page in another language or a language switch: the site is in English, and Tamil appears only where it
  is a name, inside `lang="ta"`
  ([docs/decisions/2026-12-05-an-english-site-with-tamil-names.md](docs/decisions/2026-12-05-an-english-site-with-tamil-names.md)).

- Never remove the skip link or move it from first in `<body>`, and keep one `<main id="main">` on every page
  (`site/scripts/accessibility.mjs`).
- Never add a script, another web font, analytics, a cookie or a request to another site: `site/public/_headers` allows
  only the site's own files.
- Never name the host's product or its tool outside the host's settings file, `deploy/` and the deploy workflow; write "the
  host" and "the preview tool".
- Never write an email address or a phone number in any page, file or commit, nor a family member's name unless it is
  on the approved ancestors' list.
- Never read, print or copy the names lists.
- Never write anyone's full birth date, in a file, a path, a commit message or a pull request: the year only. The hooks
  and CI refuse a full date within 40 characters of a birth word, English or Tamil; a full date
  with a year before 2025 is refused anywhere, birth word or not; a later date elsewhere, such as a decision's, is fine.
  Only a citation may hold an earlier one in a file: its line ends with `allowed-date:` and why (as an HTML comment in
  Markdown), and the reviewer reads each; no marker works in a commit message or a pull request. Lockfiles and licence
  texts (font licences and `LICENSES/`), which are not ours to change, are listed in `pyproject.toml`
  (`tool.birth-dates`). `scripts/check-birth-dates.py` and `scripts/privacy_patterns.py` are shared, byte for byte, with the
  checks of the family's own data: change them there in the same step, and their sha256 in
  `tests/test_check_birth_dates.py`.
- Never add a photo before stripping it with the command above: location, camera and author data must not be
  published.
- Never add a photo the owner did not supply unless it is from Wikimedia Commons under a licence that allows reuse,
  shows no identifiable person, and is credited on the page and in `REUSE.toml`
  ([docs/decisions/2026-12-07-licensed-photos-from-wikimedia-commons.md](docs/decisions/2026-12-07-licensed-photos-from-wikimedia-commons.md)).
- Never edit `scripts/check-suppressions.sh` by hand: copy the file again from its source and update its line in
  `tests/test_vendored.py`.
- Never run pnpm other than as `corepack pnpm` in `deploy/` or `site/`, and never `npx`.
- Never change how the site looks without remaking `docs/images/` in the same pull request (the command above).
- Never redraw or edit the drawings of the name, the peacock, the feathers and the river: a new one comes from the maintainer as new
  files.
- Never write a colour outside the tokens in `site/src/river/river.css` (both sites) and `site/src/family/family.css` (the
  family site), and write each once with `light-dark()`; a new pair goes into `tests/test_colour_contrast.py`. Sizes of
  letters come from the fluid scale, `--type-*`, in the same files.
- In `site/src/river/`, size every part of the drawing in `--u` and no words, so the banks, the river and the roots meet
  at every width. Look at 320, 390, 768, 1024, 1440, 1920 and 2560 px, in light and dark, after a change.
- The one place name beyond Salem district and the Mettur Dam stands in one line of `content/home.ts` and nowhere else,
  documents, tests and commit messages included ([docs/invariants.md](docs/invariants.md)).
- Never give a component in `site/` a `client:` directive, and never add a UI framework integration: the build then
  writes JavaScript, and the policy allows none.
- Never write a role word (husband, wife, son, daughter, keeper, or the Tamil words) on any page, in either mode or
  language: a card shows a name and years, and an unnamed partner reads "<Name>'s partner"
  ([docs/decisions/2026-12-02-genealogy-creator-and-locked-hearts.md](docs/decisions/2026-12-02-genealogy-creator-and-locked-hearts.md);
  `tests/test_build_settings.py` refuses them).
- Never show a family on the public site: no tree, no person, no name and no relationship, in any file the public
  build ships (`tests/test_build_settings.py::test_the_public_site_shows_no_family`). The tree lives only in family
  mode.
- Never add a pull-request trigger, or a secret outside the deploy job, to `.github/workflows/deploy.yml`
  (`tests/test_deploy_workflow.py`); never deploy by hand.
- A new outside link needs its host added to the last allowlist of `.gitleaks.toml` after review.
- Secrets never go in git.

## Done means

- `pre-commit run --all-files` and the push checks pass, and the preview shows the change.
- New behaviour has a test that failed before the change.
- Every document the change makes wrong is updated in the same change, and a changed decision has a new record in
  `docs/decisions/`.

## Commits and pull requests

As engineering-practices'
[section 6](https://github.com/Vercroft/engineering-practices/blob/main/STANDARD.md#6-git-pull-requests-and-merging)
says: one logical change per commit, approved identities only, no tool named, no em or en dash.
