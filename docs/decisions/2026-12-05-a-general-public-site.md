# A general public site, with every family tree behind sign-in

Date: 2026-12-05
Status: accepted; its Tamil invitation words are superseded by [An English site, with Tamil only for names and places](2026-12-05-an-english-site-with-tamil-names.md)
Supersedes: the public tree page and the home page's tree preview, in
[The family tree on phones](2026-11-29-the-family-tree-on-phones.md),
[Partners on the public tree](2026-11-29-partners-on-the-public-tree.md), [The site's design](2026-11-28-the-site-design.md)
and [Genealogy, the creator and the locked hearts](2026-12-02-genealogy-creator-and-locked-hearts.md); the default tree
file in [The tree build settings](2026-11-29-tree-build-settings.md)

## Context

The public site showed two named family trees, living relatives as unnamed boxes, and the creator linked to both. A
cousin from any other branch saw "someone else's families". A mother's side, named next to a person's name, is the
classic answer to bank security questions.

## Decision

The maintainer decided on 2026-12-05 that the public site is for anyone to get to know Vergalin, and shows no family.

- **The home page** keeps Vergalin's story, its meaning, the land the family comes from, the genealogy wording and
  Vergalin Backup.
  - Its tree preview becomes one invitation: the family tree is private, and relatives sign in on the family site to
    see it. It uses the same section, eyebrow, heading, note and button as the preview, with no new design.
  - The hero's "See the family tree" button, and the header's and footer's "Family tree" links, lead to that
    invitation.
- **The words:**

  | | English | Tamil |
  |---|---|---|
  | Heading | "Kept for the family" | குடும்பத்துக்காக மட்டும் |
  | Note | "The family tree is private, for relatives only. Sign in with your Google account to see it." | குடும்ப மரம் தனிப்பட்டது, உறவினர்களுக்கு மட்டுமே. அதைப் பார்க்க உங்கள் Google கணக்கில் உள்நுழையுங்கள். |
  | Button | "Sign in to see the family tree" | உள்நுழைந்து குடும்ப மரத்தைப் பார்க்க |

  - **The Tamil "sign in"** is உள்நுழை, the maintainer's choice. WordPress's Tamil translations of "Log in" use
    உள்நுழையவும் (54 times) and உள் நுழை (27 times)
    ([translate.wordpress.org](https://translate.wordpress.org/consistency/?search=Log+in&set=ta%2Fdefault), read
    2026-12-05).
  - **The other option** was Tamil Wikipedia's login link, புகுபதிகை.
  - **At 320 px** the Tamil heading wraps inside its column (`min-w-0`, a class the site already had).
- **The public tree page goes.** `/family-tree` and `/ta/family-tree` answer 301 with
  `https://family.vergalin.com/family-tree`.
  - **Why that address:** a relative who is signed out gets the family sign-in and then the tree, one who is signed in
    gets the tree, and an old bookmark keeps working.
  - **The host:** its redirects file allows "a file path or external link" as the destination, and "Redirects are
    always followed, regardless of whether or not an asset matches" (its static-assets redirects page, read
    2026-12-05).
  - **Google:** a permanent redirect means "Show the new redirect target in search results"
    ([Redirects and Google Search](https://developers.google.com/search/docs/crawling-indexing/301-redirects), read
    2026-12-05).
- **Family mode is unchanged.**
  - It still builds every tree, each relative seeing it from their own place. The tree page is now added in family
    mode only, from `src/pages/_family-tree.astro`, which Astro does not route on its own.
  - The family build keeps its own `_redirects` line.
  - Built from the made-up trees before and after, every family file is byte-identical except the shared stylesheet.
    That stylesheet differs only in the two tree bar selectors below, and so in its hashed name.
- **Nothing the public build ships names a family.**
  - The stylesheet's tree bar selectors named two families. They now use numbered data attributes
    (`data-bar-family`, `data-bar-link`).
  - A test scans every built file: pages, stylesheet, `_redirects` and `_headers`. It checks for the made-up tree's
    names and titles, and for any id selector in the stylesheet.
- **The public tree data goes.** `site/src/data/family-tree.json`, which held late relatives' names, is removed.
  - Nothing in the public build or its tests read it. Family mode builds from its own `TREE_DATA`, kept with the
    family's private records; the tests use made-up trees.
  - Its old versions stay in git history: rewriting history was not asked for.

## Consequences

- The public build has 5 pages: the home and the privacy policy in each language, and the 404 page.
- The privacy pages say the site shows no family. The README shows only the home picture.
- `TREE_DATA` is required in family mode. The public build reads no tree.
- `tests/test_family_tree.py` keeps only the made-up trees' years-only rules. The rules that guarded the public file
  are gone with it.
- Search engines may list the old address until they follow the redirect. The maintainer may ask Google to drop it
  sooner, in Search Console's Removals tool.
