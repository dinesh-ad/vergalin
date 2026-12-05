# The family tree on phones

Date: 2026-11-29
Status: accepted; its lines about how couples are joined and which families the page shows are superseded by
[Partners on the public tree](2026-11-29-partners-on-the-public-tree.md); in family mode only, its lines on living
private cards, one line per family and a family bar of two are superseded by
[Family mode's tree](2026-11-30-family-mode-tree-and-person-pages.md); its switch and keeper wording by
[Genealogy, the creator and the locked hearts](2026-12-02-genealogy-creator-and-locked-hearts.md); the public tree page itself is superseded by [A general public site](2026-12-05-a-general-public-site.md): the public site shows no tree; its language switch by [An English site, with Tamil only for names and places](2026-12-05-an-english-site-with-tamil-names.md)
Supersedes: the family tree card and generation lines of [The site's design](2026-11-28-the-site-design.md)

## Context

Most visitors open the site on a phone, and the tree will keep growing. The first tree page was a wide grid of
cards counted from one set of ancestors, with the living shown only as a count, in English and Tamil. The maintainer
approved a phone-first page on the canvas, in English only. The site still has no script, and the living stay
private.

## Decision

- **Families, each named after its earliest known ancestor.** The data holds families: Vahuran's family and
  Chinnathambi's family. Each family's generations are counted from 1. A word that counts from one person is true
  only for that person; a family's own count stays true for every relative who reads it. The two families meet at
  Dinesh's parents: the mother's card links to her own family, and that family links back.
- **One gold thread down the line.** Each family is a vertical list, one generation under the next. The thread follows
  the line down to Dinesh, who keeps the tree, and each brother and sister sits beside it. Phone family tree apps
  work the same way: they show one person's branch on a narrow screen and let the reader open more.
  - FamilySearch's tree app opens on a portrait pedigree: "To see more generations, tap an arrow at the top of the
    pedigree." ([Using the new FamilySearch Tree app](https://www.familysearch.org/en/blog/using-the-new-familysearch-tree-app),
    read 2026-11-29).
  - In FamilySearch's portrait view you can "click the caret icons next to a person to see siblings and their
    descendants." ([The new portrait pedigree](https://www.familysearch.org/help/helpcenter/article/the-new-portrait-pedigree-in-family-tree),
    read by the reviewer on 2026-11-29; from here the address moved, HTTP 301, and the new one answered 403).
  - Ancestry's 2012 phone app added a Family View that "shows siblings, aunts, uncles, nieces, nephews, and cousins".
    Its Pedigree View shows only the direct ancestors.
    ([Version 4 of the Ancestry.com.au app](https://blogs.ancestry.com.au/ancestry/2012/09/03/new-version-4-of-the-ancestry-com-au-app-for-iphone-ipad-and-ipod-touch/), <!-- allowed-date: the date is part of the cited page's address -->
    read by the reviewer on 2026-11-29; from here it redirected, HTTP 301, to the blog's index).
- **Couples and children.** Each couple is one card. Children are an ordered list in birth order, as a hand-drawn
  chart writes them: "Write their names left to right in birth order"
  ([Fancy family trees](https://www.familytreemagazine.com/premium/fancy-family-trees/), read by the reviewer on
  2026-11-29; the full text is for subscribers). A living child whose own family's size is known shows it as a
  fold, "Their family · N living, kept private". The fold is a `details` element whose summary is plain text, never
  a heading. WebAIM: "The <summary> element properly functions like a button"
  ([Disclosures](https://webaim.org/techniques/disclosures/), read 2026-11-29).
- **The living are private cards.**
  - **On the page:** a living person shows only "Living, kept private": no name, years, gender, photo or colour
    edge. The keeper, Dinesh, is the one living name, on the gold keeper card.
  - **In the data:** a living person carries none of those fields, and `tests/test_family_tree.py` fails on any field
    outside a short list. It is a security check: anything committed to this public repository is public for good.
  - **Ancestry:** shows the living to others as private: "To everyone else on Ancestry, living people show as
    "Private."" ([Living people in family trees](https://help-redir.ancestry.com/hc/en-ca/articles/53933332126227-Living-People-in-Family-Trees),
    read by the reviewer on 2026-11-29; from here it answered 403).
  - **WikiTree:** puts the living person first: "All living people have a right to have their profile deleted." It
    also restricts what is shown for children under 16.
    ([Help:Living People](https://www.wikitree.com/wiki/Help:Living_People), read by the reviewer on 2026-11-29; from
    here it answered 403).
- **"About", not a symbol.** Estimated years read "About 1950 to 1963"; unknown ones read "Years unknown". A word
  needs no key and reads aloud properly, where "~" does not. Legacy Family Tree: "For facts you need to use About."
  ([Date standardization](https://legacyfamilytree.com/blog/2018/07/using-date-standardization-in-genealogy-research/),
  read 2026-11-29).
- **English only.** The tree page has one copy, in English. `/ta/family-tree` answers 301 to `/family-tree` from the
  host's redirects file, a plain-text `_redirects` in the built folder with one redirect per line. The Tamil pages
  keep their Tamil words for the tree and link to it with `hreflang="en"`. On the tree page the language switch
  sends Tamil readers to the Tamil home page. The home pages' preview still shows the two couples with their Tamil
  names.
- **A one-row header on phones, and a Menu link.** Below 640 px the header is one row: the logo, VERGALIN, a short
  EN and த switch, and a Menu link. The link jumps to the footer's list of every page, which ends with Back to top.
  It is a plain link, so it works for every reader and needs no script. A `details` element was not used for it.
  - Cloud Four found that a details burger menu confuses voice control and screen readers: "it’s not an inclusive
    solution." ([A details element as a burger menu is not accessible](https://cloudfour.com/thinks/a-details-element-as-a-burger-menu-is-not-accessible/),
    read 2026-11-29).
  - O'Reilly's Mobile Web Triage calls the anchor-to-bottom menu "one of the most common (and most accessible)"
    phone navigation patterns. ([Mobile Web Triage, chapter 5](https://www.oreilly.com/library/view/mobile-web-triage/9780133817553/ch05lev2sec3.html),
    read by the reviewer on 2026-11-29; from here it answered 403).

  Wider screens keep the header of [the rich hero record](2026-11-29-the-rich-hero-and-glass.md).
- **Phones first, two columns from 1100 px.** The page is laid out for 320 to 430 px. From 1100 px the two families
  sit side by side. There is no glass on the page except the header.
- **Contrast**, measured in Chrome on the rendered page at 320, 390, 768 and 1440 px. All text is made transparent
  and each text line box is scored against its worst pixel. The header is measured at every 300 px of scroll on the
  home pages, the tree page and the 404. All 105 text pairs pass AA. The lowest:

  | Text | Ground | Lowest ratio |
  |---|---|---|
  | "Joins Vahuran's family at Dinesh's parents" (`#8A5E1E`) | the page | 5.09 |
  | "Dinesh's line" tag (`#8A5E1E`) | `#FFF4DE` | 5.20 |
  | Keeper badge, the bar's red segment, the current language (`#FFF6EE`) | the red gradient | 5.60, 5.63, 5.71 |
  | "Living, kept private" (`#5A4A3E`) | sand `#EFE6D6` | 6.83 |

## Consequences

- A new family is a new entry in `site/src/data/family-tree.json`, as `CONTRIBUTING.md` describes. A living person
  stays `{"living": true}`, plus the fields the guard allows.
- The tree page has no Tamil copy. A Tamil tree page would be a new decision, with its own words for the generations
  and the cards.
- "Their family" counts are added only when the family gives them.
