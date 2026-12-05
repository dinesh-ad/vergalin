# An English site, with Tamil only for names and places

Date: 2026-12-05
Status: accepted
Supersedes: the Tamil pages and the English and Tamil switch, in [The site's design](2026-11-28-the-site-design.md),
[The family tree on phones](2026-11-29-the-family-tree-on-phones.md),
[Genealogy, the creator and the locked hearts](2026-12-02-genealogy-creator-and-locked-hearts.md),
[A measured accessibility baseline](2026-12-05-a-measured-accessibility-baseline.md),
[A general public site](2026-12-05-a-general-public-site.md) and
[The infinity sign joins two partners](2026-12-05-the-infinity-sign-joins-two-partners.md)

## Context

Every page had a Tamil copy at `/ta`, and a switch in the header. Keeping two languages in step doubled every word on
the site, and the family reads the site in English. What is Tamil about the family is its names: the places it comes
from, and the Tamil word its own name comes from.

## Decision

The maintainer decided on 2026-12-05 that the site is in English. On being asked about family mode, the maintainer
chose both builds.

- **No Tamil pages.** `/ta` and `/ta/privacy` are gone, as is the English and Tamil switch in the header. So are the
  Tamil words that served them and the 404 page's Tamil half.
  - The old addresses answer 301: `/ta` with `/`, and `/ta/privacy` with `/privacy`. `/ta/family-tree` keeps its
    line.
  - The family build writes the same lines for its own site.
- **Tamil stays only where it is a name,** each word inside `lang="ta"`, so a screen reader reads it in Tamil (WCAG
  3.1.2, Language of Parts).
  - **The five places,** shown beside their English names, as "Mettur · மேட்டூர்". The spellings come from Tamil
    Wikipedia (read 2026-12-05):

    | English | Tamil | Source |
    |---|---|---|
    | Tamil Nadu | தமிழ்நாடு | linked from English Wikipedia's article |
    | Salem district | சேலம் மாவட்டம் | linked from English Wikipedia's article |
    | Mettur | மேட்டூர் | linked from English Wikipedia's article |
    | Mecheri | மேச்சேரி | linked from English Wikipedia's article |
    | Amaram | அமரம் | the article அமரம் ஊராட்சி (Amaram Gram Panchayat, in Mecheri block, Salem district) |

    English Wikipedia's "Amaram" is a page of the same name, probably not the village, so it was not used as the
    source.
  - **The Tamil word the name Vergalin comes from,** வேர்களின், with வேர், in "Our name".
  - **The wordmark's Tamil name,** வேர்களின், under VERGALIN in the header on every page.
- **People's names** in English and Tamil on the family site are a later decision. This one does not touch them.
- **The public tree's code,** which no build used once the public site stopped showing a tree, is removed with its
  stylesheet rules.
  - Two classes that only the removed tree brought into the shared stylesheet, and that family markup still needs,
    are named once in `global.css` (`@source inline`).
  - Because family mode's stylesheet reads `global.css` by reference, it gains one rule, `.border-tree-gold`. The
    shared stylesheet already holds the same declaration, so nothing looks different.

## Consequences

- The public build has 3 pages: the home, the privacy policy and the 404 page.
- The Tamil font subset stays, for the names.
- The accessibility checker finds one keyboard group, the English layout, in a public build.
