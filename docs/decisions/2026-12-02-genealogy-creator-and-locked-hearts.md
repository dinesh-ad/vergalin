# Genealogy, the creator, no role words, and the locked hearts

Date: 2026-12-02
Status: accepted; its couple sign, the locked hearts, is superseded by
[The infinity sign joins two partners](2026-12-05-the-infinity-sign-joins-two-partners.md); the public tree page's description it sets is superseded by [A general public site](2026-12-05-a-general-public-site.md); its language switch and Tamil description by [An English site, with Tamil only for names and places](2026-12-05-an-english-site-with-tamil-names.md)
Supersedes: in [The family tree on phones](2026-11-29-the-family-tree-on-phones.md), the "EN and த" switch and the
"Keeper" badge and wording; in [Partners on the public tree](2026-11-29-partners-on-the-public-tree.md), the two
interlocking rings and the word "keeper"; in
[Family mode's tree](2026-11-30-family-mode-tree-and-person-pages.md), the line that the public tree still reads
"Keeper of the roots"; in [The site's design](2026-11-28-the-site-design.md), the role words on the family tree cards.

## Context

The site is the family's genealogy but never said the word, the phone switch showed a lone "த", and the public tree
still read "keeper", "Husband", "Wife", "Son" and "Daughter". The maintainer's rule is for every page: the creator never
changes while a keeper may, and no page names anyone by a role word. The maintainer also wanted the couple sign to be
two locked hearts in place of the two rings.

## Decision

- **Genealogy** is said in the README, in the home pages' descriptions and in the family tree page's description. The
  Vergalin Backup clause that Google's verification reads is unchanged. The tree page has one English copy, so its
  description is English only.
- **The Tamil word is வம்சாவளி**, confirmed by the maintainer. The Madras Tamil Lexicon's headword வமிசாவளி, the older
  spelling, is "Genealogical tree" ([Tamil Lexicon](https://dsal.uchicago.edu/cgi-bin/app/tamil-lex_query.py?qs=%E0%AE%B5%E0%AE%AE%E0%AE%BF%E0%AE%9A%E0%AE%BE%E0%AE%B5%E0%AE%B3%E0%AE%BF&searchhws=yes&matchtype=exact),
  read 2026-12-02). Tamil Wikipedia has 397 pages with the modern spelling and no article for the subject, and Tamil
  Wiktionary lists வமிசாவளி among its words for "genealogy" (both read 2026-12-02). Rejected: மரபியல் is genetics;
  கொடிவழி is first "Footpath" in the Lexicon; குலமுறை also carries caste and custom; மரபாய்வு names the study.
  வம்சாவளி can also mean "of ... origin", as in இந்திய வம்சாவளி.
- **Description lengths** are 117 (English home), 105 (Tamil home) and 155 (tree page) characters. Google: "There's no
  limit on how long a meta description can be, but the snippet is truncated in Google Search results as needed,
  typically to fit the device width." ([Snippets](https://developers.google.com/search/docs/appearance/snippet), read
  2026-12-02). The word comes early, so a truncation keeps it.
- **Creator, everywhere.** The public data's field, the types and the gold card's classes are `creator`, as in family
  mode; the rules of the living-person guard are the same. "Keeps this family tree" is gone from the card. Family mode
  ignores a `keeper` in its data; only `creator` is read.
- **No role words, on any page, in either language.** A card shows a name and years. The ring's shape (a woman's is
  double) and a hidden word say man or woman, in the page's language on the home preview (ஆண், பெண், and பாலினம்
  பதிவில் இல்லை for "not recorded", all the maintainer's words). The public tree has a small key. A generation says
  "their child" or "their children". Someone unnamed reads "<Name>'s partner", never by a living person's name in public
  mode. A person page calls the creator's own child "child".
- **The Tamil switch** says தமிழ் at every width. Measured in Chrome at 320, 340, 360, 374, 375 and 390 px, light and
  dark: no overflow, and at least 13.7 px between the wordmark and the switch. Below 375 px the pills' padding is 4 px
  (from 10), the wordmark 15 px (from 17) and the header's side padding 8 px (from 10); with the old sizes the row fits
  only from about 356 px. The English pill is 24.6 px wide at least (WCAG 2.2 SC 2.5.8 asks 24).
- **(Superseded by [The infinity sign joins two partners](2026-12-05-the-infinity-sign-joins-two-partners.md).)**
  **The couple sign is two locked hearts**, an original drawing, one inline SVG: a 24 x 24 grid, a 2 px stroke, round
  caps and joins, 1 px of padding, and gaps at the two crossings so that it reads as locked. The end points are on whole
  or half pixels. It follows Lucide's icon guide (2 px strokes, at least 1 px padding; read by the reviewer on
  2026-12-02). It is 24 px everywhere; at 18 px the gaps close. It takes the text colour, so it follows both schemes and
  forced colours, where it was seen in Chrome, light and dark. The token it uses, `tree-tag`, keeps 4.5:1 on the page,
  card and sand grounds (`tests/test_colour_contrast.py`). Beside a couple it is `aria-hidden`; the key names it "Two
  locked hearts" and reads "joins two partners". Tabler Icons' "hearts" (MIT) was drawn beside it and not used: one heart
  in front of another, not locked.

## Consequences

- The public tree, family mode and the key share one component, `MarriageSign.astro`.
- `tests/test_build_settings.py` fails if any page holds a role word, the word keeper, or a lone த in the switch.
- The private family data still carries `keeper` beside `creator`; its own tidy-up comes later.
