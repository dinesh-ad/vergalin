# Partners on the public tree

Date: 2026-11-29
Status: accepted; its couple sign and the word keeper are superseded by
[Genealogy, the creator and the locked hearts](2026-12-02-genealogy-creator-and-locked-hearts.md); what it says about the public tree is superseded by [A general public site](2026-12-05-a-general-public-site.md): the public site shows no tree, and family mode keeps the partners
Supersedes: the phones record's lines about how couples are joined and which families the page shows, in
[The family tree on phones](2026-11-29-the-family-tree-on-phones.md)

## Context

The public tree shows the families of the keeper's blood line, and couples within them. A partner is a person in
their own right, and a living partner's place in someone else's family is theirs to share or not. Marriages also
end. The tree needs a rule for partners that holds for every family, and a way of showing a couple that reads at a
glance on a phone, in any language.

## Decision

- **The partner rule.** It is written once, in `CONTRIBUTING.md` under "Family tree data", "Partners":
  - **A living person's partner** is shown only where leaving them out would invite a wrong guess, and then only as
    a private card. The keeper carries a name and no partner or children on the public tree.
  - **A former partner of a living person** is never recorded in public data; any children count in that person's
    own family number.
  - **On the private family site** the person concerned decides. By default it shows their children only; with
    their consent a former partner appears as "Former partner".
  - **For people who have passed away,** a marriage that ended may be recorded as a plain fact if the family wants
    it.
- **Sources for the rule:**
  - WikiTree's advice for keeping a spouse private is to leave the marriage out entirely: "do not enter the
    marriage on WikiTree" ([Marriage privacy](https://www.wikitree.com/wiki/Help:Marriage_Privacy), read by the
    reviewer on 2026-11-29; from here it answered HTTP 403).
  - FamilySearch asks for consent before any living person is entered: "Do not enter any information about living
    individuals without their permission."
    ([Adding living relatives](https://www.familysearch.org/en/help/helpcenter/article/how-do-i-add-living-relatives-to-a-person-in-family-tree),
    read by the reviewer on 2026-11-29; from here it answered HTTP 301 to another host, which was not followed).
- **The tree holds only the blood families.** `tests/test_family_tree.py` fails on any family that is not on its
  list, and on a keeper with a partner or children. A new blood family is added to the list in review.
- **Couples are joined by the marriage sign.** It is the genealogical sign of two interlocking rings, the shape of
  Unicode U+26AD.
  - **Why this sign:** genealogy charts and software already use it, and it needs no translation. Tamura Jones lists
    it among the signs Unicode 4.1 added: "Genealogy symbols added in Unicode 4.1 (2005-03-31) include" <!-- allowed-date: a quotation of when Unicode added the sign -->
    ([Genealogy symbols](https://tamurajones.net/GenealogySymbols.xhtml), read 2026-11-29). On the Gramps forum: "The
    double rings are the genealogical symbol for marriage."
    ([How to show a wedding date](https://gramps.discourse.group/t/how-to-show-a-wedding-date/6294), read
    2026-11-29).
  - **How it is drawn:** a small inline SVG, so it needs no font, in `#8A5E1E` between two thin dashed rules.
  - **For screen readers:** the sign is `aria-hidden`. Each couple is a list labelled "Couple", so screen readers hear
    the two people as a pair.
  - **Explained once:** the footnote shows the sign as an image named "Two interlocking rings", followed by "joins a
    couple."
- **The sign's contrast.** WCAG 2.2 asks for 3:1 for "Parts of graphics required to understand the content"
  ([Understanding 1.4.11](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast), read 2026-11-29). Measured
  in Chrome on the rendered page:
  - **Method:** the sign is made transparent and scored against the worst pixel behind it, at 320, 390, 768 and
    1440 px, on every couple, the private ones on sand included.
  - **Result:** at least 5.09:1.

## Consequences

- A partner appears in the public data only under the rule above, and only as a private card while they live.
- The page has no word for the bond between two people, only the sign, so no word needs translating or explaining
  beyond the footnote.
- A new blood family needs a review that adds it to the guard's list.
