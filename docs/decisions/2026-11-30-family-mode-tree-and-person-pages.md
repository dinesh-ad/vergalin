# Family mode's tree: everyone named, branches that open, and a page per person

Date: 2026-11-30
Status: accepted; its line on the public tree's keeper wording is superseded by
[Genealogy, the creator and the locked hearts](2026-12-02-genealogy-creator-and-locked-hearts.md), and the second
addendum's line on how a person relates to the creator by
[Every relative sees the tree from their own place](2026-12-02-every-relative-sees-the-tree-from-their-own-place.md);
its look (rows, edges and rings, pills, the family bar, "In numbers", the one page of everyone) is superseded by
[The river design of the family site](2026-12-31-the-river-design-of-the-family-site.md)
Supersedes: for family mode only, the lines of [The family tree on phones](2026-11-29-the-family-tree-on-phones.md)
that show the living as "Living, kept private", follow one line per family, and fix the family bar to two families.
The public tree keeps them.

## Context

A family build showed only each family's one line. Most relatives in the data never appeared, unnamed people read
"Living, kept private", and the family bar knew two families. The maintainer asked for:
- everyone shown;
- branches that open and close, and one control that opens everything;
- a design that still works as relatives are added, past 40 people today.

The site runs no script and its policy forbids one. The public build must not change by a single byte.

## Research (read 2026-11-30)

- **Hover cannot open a branch.**
  - MDN, `hover: none`: "The primary input mechanism cannot hover at all or cannot conveniently hover"
    ([hover](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/hover)).
  - WCAG 2.2 SC 1.4.13: "Content which can be triggered via pointer hover should also be able to be triggered by
    keyboard focus" ([1.4.13](https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus.html)).
  - The APG disclosure opens on "Enter" and "Space"
    ([Disclosure](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/)).
  - So hover only tints a branch, and a click, tap, Enter or Space opens it: a native `<details>` does all of it.
- **One control to open everything.**
  - NN/g: "Consider including an Expand All and Collapse All button"; accordions "diminish content visibility and
    increase interaction cost" ([accordions on desktop](https://www.nngroup.com/articles/accordions-on-desktop/)).
  - GOV.UK's accordion "uses JavaScript"
    ([accordion](https://design-system.service.gov.uk/components/accordion/)).
  - The site cannot use it.
- **The icon.** NN/g: "The caret icon most clearly indicated to users that it would open an accordion in place"
  ([accordion icons](https://www.nngroup.com/articles/accordion-icons/)). The site's fold already turns a caret.
- **Large trees.**
  - Ancestry's patent US 12,248,497, "Family tree interface": a vertically arranged tree "becomes difficult for a user
    of a genealogical research service to understand or manage", and "a user can easily get "lost" in a large family
    tree interface" ([patent](https://patents.google.com/patent/US12248497B2/en)).
  - Gramps Web's "Hourglass Graph" "Combines ancestors above and descendants below the selected person in a single
    view" ([tree charts](https://www.grampsweb.org/user-guide/tree/)).
- **Native CSS, from MDN's Baseline notes:**
  - `<details>` has been widely available since January 2020;
  - `:has()` since December 2023;
  - `::details-content` is newly available since September 2025;
  - `interpolate-size` has limited availability, so branches open without animation.
- **Components.**
  - shadcn/ui: "This is not a component library. It is how you build your component library"
    ([docs](https://ui.shadcn.com/docs)).
  - bejamas/ui (MIT, Tailwind v4): Card, Badge, Avatar, Separator and Breadcrumb "are CSS-only and ship zero
    JavaScript" ([docs](https://ui.bejamas.com/docs)). Its Accordion, like fulldotdev/ui's, needs `@data-slot`'s
    script.
  - A third candidate, emhamitay/astro-ui, has no licence file.
- **Not read:** FamilySearch's help centre answers a "browser not supported" page to a fetch, so it is not cited here.

## Decision

- **Two views, family mode only.**
  - **The tree page** follows the creator's line through every family. The line is worked out from the data, as the
    creator's ancestors.
  - **Branches:** every other member with children has a closed branch: "<Name>'s family", with the number of
    children and of everyone below. Branches nest three deep. Deeper, a link leads to that person's page, so a branch
    many generations deep stays readable on a phone.
  - **Person pages:** each person has a page at `/people/<id>`: parents above, the couple, children below, and
    brothers and sisters beside. The address holds an id, never a name.
  - **Everyone:** one list by family and generation, then A to Z, with a letter index.
- **"Open every branch" is a second page,** `/family-tree/all`, with every branch open and "Close every branch" back.
  - A script would break the no-script policy.
  - CSS with `:has()` would show a branch that a screen reader still hears as closed.
  - A second page is open for every reader and prints in full.
- **Words.**
  - The creator's card reads "Creator of the family tree". The creator is one person and never changes; keepers of
    branches may come later.
  - An unnamed person reads by relationship: "<Name>'s partner", never husband or wife.
  - The heading is "Our family tree".
- **Top-level families and family branches** (after the maintainer's local check):
  - A family is a section of its own when it holds the creator or one of the creator's ancestors, or when no partner
    comes from it, so none is ever lost.
  - Any other family, such as the one a partner comes from, opens as a closed branch under that partner's card. It
    shows its people count, its root couple and children, its own branches, and the same nesting rule.
  - A later partner from the same family links to that branch.
  - Only top-level families have a section, a place in the family bar, and "Joins …" lines with a link to the couple.
  - A "from" badge leads to the family's section, or else to the family root's page; on person pages, always to the
    root's page.
- **The family bar** stays under the header and wraps onto a second line on phones, so no family is cut off.
- **Person pages** leave out an empty Children section, and on the creator's own page "Creator of the family tree"
  shows once, in the header card.
- **Components:** bejamas/ui's five CSS-only components, copied by hand at commit
  `efdae3c3d2576149b3c1db3631473ad2a1f09f04` into `site/src/family/ui/` and restyled. Each file says what changed.
  `REUSE.toml` records their MIT licence. No package is added.
- **The public build stays byte for byte the same:**
  - Family mode's code and stylesheet live only in `site/src/family/`, which the site's own stylesheet does not scan.
  - The tree page reaches family code only through the `@tree-page` build alias. Importing a family component puts its
    stylesheet on a page even when it is not shown, and a second `/family-tree` route collides.
  - Family mode's stylesheet states the site's layer order and keeps its utilities in the site's `utilities` layer.
    Unlayered, they overrode the header's `lg:hidden`.
  - It names each folder it scans: a `**` glob silently left `site/src/family/ui/` out.
  - `tests/test_public_build.py` compares the whole public build with a manifest of main's.

## Built for later, none of it now

- **Many generations under anyone:** branches stop at three, and person pages go any depth.
- **More than one keeper:** `creator` is one person and never moves. Keepers per branch would be a separate field;
  the line followed per family would be that family's keeper's.
- **"Start from me":** a signed-in relative could open at their own page. The host would map an email to an id from
  a private list kept outside every repository, like its allow list; the pages stay as they are.
- **Ids that last:** addresses use ids, so ids must never change or be reused. The private data's own checks enforce
  that.
- **Any number of families joining at any couple:** joins are a list, and a family off the creator's line opens
  where its partner is.
- **A Tamil tree page:** it would need `ta` on the living in the private data, its own words for the generations, and
  a family-mode answer for `/ta/family-tree`, which public mode redirects to `/family-tree`.

## Consequences

- A family build has more pages: one per person, `/people` and `/family-tree/all`. A public build has none of them,
  and the manifest test fails if one appears.
- Family data needs an `id` on everyone, the living included (CONTRIBUTING.md, "Build settings").
- The public tree still reads "Keeper of the roots". Changing it is a public change of its own, which updates the
  manifest.

## Addendum (2026-11-30): men, women and not recorded

### Context

The maintainer asked for men and women to be told apart at a glance on every card in family mode, with a third,
neutral colour for anyone whose gender is not recorded: today one unnamed partner, later anyone who prefers it or a
new child not yet recorded. Until now only the deceased carried a gender, and the family data's own checks refused
one on the living.

### Decision

- **Three colours from the site's palette.** The site's teal (kaveri, `#1e5a57`) for men and its red (temple,
  `#8a2b1e`) for women, as the deceased cards already used, and a warm stone (`#8c7a64`) when not recorded. The stone
  is a new token, `--color-unrecorded`, in `site/src/family/family.css` only. It is the site's living sand
  (`#a8977a`) darkened, because that sand gives only 2.78:1 on a card.
- **Where.** Every person's row in a card gets a 4 px left edge in its colour: the living, the deceased and the
  creator. A couple card shows both colours. The avatars of the living get a ring in their colour. The deceased keep
  their tinted avatars and role words ("Husband", "Wife"), and the creator keeps the gold ring. The living carry no
  role words.
- **Shape as well as colour.** A man's ring is single, a woman's double (a thin second ring inside the red one),
  and "not recorded" is dashed. The double ring is a 1 px outline pulled 4 px inside the avatar: "A negative value
  places the outline inside the element." ([outline-offset](https://developer.mozilla.org/en-US/docs/Web/CSS/outline-offset)).
  The deceased women have it too, so the legend's shapes hold for everyone (the maintainer's choice, after the
  mockup).
  - Why: WCAG 2.2 SC 1.4.1 asks that "Color is not used as the only visual means of conveying information"
    ([Use of Color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)). In greyscale the teal and the
    red are the same grey (CIELAB L\* 34.6 and 32.3; the stone is 52.3), so colour alone fails anyone who sees no
    colour.
- **Screen readers.** Each row, the person page's header and each entry on Everyone carry visually hidden "man",
  "woman" or "gender not recorded".
- **Legend.** Small avatars with "Man", "Woman" and "Not recorded", after "Years marked about..." on the tree page and
  the all-open page, at the foot of person pages, and on Everyone, whose avatars carry the colours too.
- **Data.** In family data, `gender` on a living person is `"man"` or `"woman"`, or absent (not recorded). Public
  data never gives a living person a gender, and the public build does not change (the manifest test).

### Numbers (2026-11-30)

Worked out with coloraide 8.16 (installed pinned by its hash) and checked in Chromium's own colour-vision
simulation (`Emulation.setEmulatedVisionDeficiency`, HeadlessChrome 156.0.8078.4).

Non-text contrast: WCAG 2.2 SC 1.4.11 asks for "a contrast ratio of at least 3:1 against adjacent color(s)" for
"Parts of graphics required to understand the content"
([Non-text Contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)).

| Colour | Card | Sand | Page (sandalwood) | Avatar fill, top | Creator's card |
| --- | --- | --- | --- | --- | --- |
| Man, kaveri `#1e5a57` | 7.72 | 6.39 | 7.09 | 7.60 | 7.25 |
| Woman, temple `#8a2b1e` | 8.39 | 6.94 | 7.70 | 8.25 | 7.87 |
| Not recorded, stone `#8c7a64` | 4.03 | 3.34 | 3.70 | 3.97 | 3.79 |

The woman's inner ring against the fill it sits on: 8.26 (the living's fill, top), 6.94 (its foot, sand) and 7.09
(the deceased women's tint).

Colour-vision differences, CIEDE2000 between each pair (higher is further apart):

| Vision | Man and woman | Man and not recorded | Woman and not recorded |
| --- | --- | --- | --- |
| Typical | 43.1 | 30.2 | 27.4 |
| Protan (Brettel; Machado) | 16.9; 18.0 | 18.4; 18.4 | 22.4; 22.0 |
| Deutan (Brettel; Machado) | 25.6; 25.8 | 24.7; 25.1 | 18.9; 18.6 |
| Tritan (Brettel) | 43.4 | 35.3 | 24.5 |
| None (achromatopsia), L\* apart | 2.3 | 17.7 | 20.0 |

In the common deficiencies the three stay apart; with no colour vision, man and woman differ only by the ring's
shape, which Chromium's achromatopsia simulation shows clearly.

### Consequences

- Family data may carry `gender` on the living (CONTRIBUTING.md, "Build settings"); the public format still refuses
  it (`tests/test_family_tree.py`).
- A new kind of person (another gender word, say) needs a colour and a shape of its own, its hidden words and its
  legend entry: a reviewed change to this addendum.
- The rules and their tests: [docs/invariants.md](../invariants.md), "Men, women and not recorded".

## Second addendum (2026-11-30): the review of the live site

### Context

The reviewer checked the live family site signed in and found seven things to fix, then four more on a second look:
role words on cards, no way to tell who was born into a family from who joined it, child counts that claimed more
than the data knows, birth years and ages, small tap targets, "keeper" on the sign-in pages, person pages that did not
say how someone relates to the creator, an "On their own" heading, an empty "Brothers and sisters", a see-through
family bar that slid under the header, and an age that broke across two lines.

### Research (read 2026-11-30)

- **Blood and marriage.** "kinship terminologies distinguish between relatives by blood and marriage"
  ([Kinship terminology](https://en.wikipedia.org/wiki/Kinship_terminology)). In a family-history chart, "Spouses'
  names join children's names and nuclear families of parents and children branch off to grandchildren", and "a
  descendant chart, which depicts all the descendants of an individual, will be narrowest at the top"
  ([Family tree](https://en.wikipedia.org/wiki/Family_tree)). No page read says in so many words how a chart draws a
  partnership apart from descent; the design below follows the reviewer's description of that convention, and
  WikiTree's help on descendant charts refused the fetch, so it is not cited.
- **Child counts.** GEDCOM 7 (FamilySearch GEDCOM 7.0.18,
  [specification](https://gedcom.io/specifications/FamilySearchGEDCOMv7.html)):
  - in its family attributes, a family's `NCHI` is "The number of children that belong to this family", and in its
    individual attributes, a person's is "The number of children that this person is known to be the parent of (all
    marriages)";
  - "An assertion that an event did not occur should be encoded using the NO structure" (3.3.1), and "Unlike events,
    the presence of an attribute is sufficient to assert the attribute applied to the individual" (3.3.2).
  - The specification has no sentence telling "no children" from "unknown" for `NCHI`. The reading here: a count is
    a claim only when the data makes it, as an `NCHI` would; without one, the children shown are the known ones.
- **Tap targets.** WCAG 2.2 SC 2.5.8: "The size of the target for pointer inputs is at least 24 by 24 CSS pixels,
  except when:", among them "Inline": "The target is in a sentence or its size is otherwise constrained by the
  line-height of non-target text;" ([2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)).
- **Cousins.** "A cousin is a relative who is the child of a parent's sibling; this is more specifically referred to
  as a first cousin", and "The removal is the difference between the number of generations from each cousin to the
  common ancestor" ([Cousin](https://en.wikipedia.org/wiki/Cousin)).

### Decision

- **No role words.** No one reads "Husband", "Wife", "Son" or "Daughter", living or not: not everyone marries, and the
  colours and ring shapes already say man or woman. "Former partner" stays. Years that are not known read "Years not
  recorded"; the deceased keep their years.
- **Born in, or joined.** In the data an entry is born into its family and its `partner` joined it, the ancestors'
  partners included. The person born in is the main card on the thread; the partner is an attached card below it,
  indented, lighter and smaller, joined by the marriage sign, with "Joined the family" and "from <family>" when known.
  The same holds on the all-open page, inside a partner's own family (where they are the main card), on person pages
  ("With their partner", and "Joined <family>" on the page of someone who joined) and on Everyone, where each partner
  sits under the person they joined, never as a member of that generation. The line badge stays on the creator's
  ancestors only.
- **Counts.** `"childrenComplete": true` on the entry holding the children says the list is complete: "Their children
  · 6", "6 children". Without it the count says "known" ("Their children · 1 known", "1 known child") with a quiet
  "More may not be recorded." Generation headings, branch pills, person pages and "In numbers" follow it, and
  "Brothers and sisters" follows the parents' list; the section is left out when there are none, as Children is.
- **Years and ages.** `born` is the official year and `actualBorn` the actual one where they differ, as the owner's
  family records keep them: "Born 1993 · officially 1994" (made-up years, from the test fixture). The living with an exact year add "turns N this year",
  from the actual year and the build's UTC year, with no-break spaces so it never splits; the private deploy rebuilds
  the site each 1 January so ages move on.
- **Tap targets.** Name links are 44 px tall on phones and at least 24 px elsewhere; branch pills and "See" links 44
  px on phones and 32 px from 640 px; "from" badges, breadcrumbs and the A to Z links at least 24 px. Measured in
  Chromium (HeadlessChrome 156.0.8078.4) at 390 and 1440 on every family page: none under 24 px and no overflow.
- **Sign-in pages** name "the creator of the family tree".
- **How a person relates to the creator** (`site/src/family/kinship.ts`): the nearest common ancestor and the
  generations from each side give parent, grandparent, child, sibling, nephew or niece, uncle or aunt with their
  "great-" and "grand-" forms, and cousins by degree and removal ("cousin once removed"). An unrecorded gender takes
  the neutral word ("parent's sibling"). The creator's partner reads "<creator>'s partner"; someone with no blood tie
  to the creator relates to the creator's partner ("<partner>'s brother"); a partner of either side reads "<X>'s
  <relation>'s partner"; where nothing can be worked out, the page says nothing.
- **No "On their own".** A person without a partner shows their card with no heading.
- **The family bar** keeps the glass rim and shadow on a solid card background, so the cards under it never show
  through. It sticks only where the header is one row: 4 px below it under 640 px and 8 px below it from 1024 px
  (measured after scrolling, at eight widths). In between the header wraps to two rows, so the bar scrolls with the
  page instead of hiding under it. Only `max-sm:sticky` and `lg:sticky` are used: the site's stylesheet makes
  `.sticky` too, in the same layer and later, so a plain `sticky` would win over a breakpoint's `static`.

### Consequences

- Family data may carry `actualBorn` and `childrenComplete` (CONTRIBUTING.md, "Build settings"); the public format
  carries neither.
- A child list says "known" until the data says it is complete, so marking a list complete is a deliberate act.
- Ages are right for the year the site was built in; without a yearly build they would stop moving on.
- The rules and their tests: [docs/invariants.md](../invariants.md), "The review of the live site".
