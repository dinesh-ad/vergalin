# Every relative sees the tree from their own place

Date: 2026-12-02
Status: accepted
Supersedes: in [Family mode's tree](2026-11-30-family-mode-tree-and-person-pages.md), the second addendum's line on how
a person relates to the creator, which is now what someone not linked to a person in the tree sees, and its words
"grandson" and "granddaughter".

## Context

Person pages said how each person relates to the creator ("<creator>'s cousin"). For any other relative who signs in
that reads wrong: their own father would be the creator's uncle. The maintainer wants each relative to see the tree from their
own place: their own card marked as them, their relations in their own words, and the site starting from them. The
pages hold no script, and the host that serves a family build knows who signed in and can rewrite each answer, so one
build must hold every viewpoint.

## Research

- **Ancestry** has a home person and, apart from it, "who you are in this tree"; with yourself set, "you'll see how each
  person in the tree is related to you when you go to their profile"
  ([Assigning a Home Person in a Tree](https://help-redir.ancestry.com/hc/en-gb/articles/53933270285715-Assigning-a-Home-Person-in-a-Tree),
  read by the reviewer on 2026-12-02; it refused an automated fetch, so this record did not check the words).
- **FamilySearch** shows the signed-in person's relationship ("My Grandmother", "My First Cousin"), and "Relationship
  Unknown" when it finds none ([View My Relationship](https://www.familysearch.org/en/help/helpcenter/article/what-is-view-my-relationship-in-family-tree),
  [Relationship Unknown](https://www.familysearch.org/en/help/helpcenter/article/relationship-unknown), read by the
  reviewer on 2026-12-02; both refused an automated fetch, so this record did not check the words).
- **Gramps** leaves a gap for relatives by partnership. A user writes "when I go to an Aunt and select a niece's husband,
  it comes up no relation", and no one in the thread confirms a fix
  ([Add Nephew in Law to relationship.py](https://gramps.discourse.group/t/add-nephew-in-law-to-relationship-py/7479),
  read 2026-12-02). Here everyone joined to the viewer, by blood or by partners, gets a line.

## Decision

### Words

- `relationTo(viewer, id)` in `site/src/family/kinship.ts` finds the route from the viewer to a person: steps by blood
  (the nearest common ancestor, as before) and to a partner, the fewest partner links first, then the fewest steps,
  then generations. Two steps of one kind never follow each other. A route is found from whichever id sorts first and
  turned round for the other, so two people's views are each other's inverse.
- It reads "This is you", "Your father", "Your partner's brother", "Your brother's partner", "Your partner's sister's
  partner". Never "in-law", which assumes a marriage, and never a role word; a child is "child", and everyone's
  children's children are "grandchild" and "great-grandchild", in the creator's view too. Niece and nephew stay.
- **At most three possessive steps**, which is at most two partner links. Past that: "Family by partnership, through
  <family>", the first family on the path, from the viewer's side, that the person belongs to; where that is a family
  the viewer belongs to, "Family by partnership, in your family". A word for someone whose gender is not recorded may
  itself hold a step ("sibling's child"), so of two people one may read by family while the other keeps a line.
- A sibling's great-grandchild with no recorded gender read "great-sibling's grandchild"; it reads "sibling's
  great-grandchild", in every view.

### The markup, and what the host does

Three marks, on elements that are never inside one another:

| Mark | In the build | Viewer linked to a person | Not linked |
|---|---|---|---|
| `data-for-viewer="<id>"` | `hidden` | keep only their own, without `hidden` | remove |
| `data-for-viewer=""`, the creator's view | shown | remove | keep |
| `data-not-for-viewer="<id>"` | shown | remove on that id, else keep | keep |

- The creator's view is shown in the build, so a page that no host rewrote reads as it did before this change.
- Where a viewer has no element of their own, the place shows nothing.
- `data-not-for-viewer` is for words everyone reads but one person: "With their partner" on someone's page, where that
  person reads "With your partner". Without it every other viewer would need a copy.
- Viewers are the living, the unnamed included. An element holds only what the page already shows every signed-in
  relative, and an id, never an email.
- The sign-in pages, the privacy pages and the 404 hold no mark.

### Places

- The line on a person page; "Back to you" and "Start from you" in place of the creator's, except on the viewer's own
  page.
- "You" on the viewer's own cards: a pill in ink with paper's words, reversed in the dark scheme. The creator's gold
  and red badge, the line's tag, and the red and teal that say woman and man are other colours.
- On the viewer's own page, "With your partner", "Your children", "Your brothers and sisters", and the same in "In
  numbers".
- A line at the top of the home and tree pages: "Welcome. You are in <family>, generation N." with a link to their
  page. The family is the one they were born into; someone who only joined reads "You joined". It is in English on the
  Tamil home page too, for now, as Sign out is. On the home page it sits inside the hero: the hero's sky starts under
  the header and covered a line placed above it.
- The gold thread and "Creator of the family tree" stay: they are about whose tree it is.
- The home page is shared with the public site, so the line comes through the `@viewer-welcome` alias, which a public
  build points at a component that writes nothing. It uses only classes the site's stylesheet has, so the home page
  loads no second stylesheet.

### Numbers (2026-12-02, the made-up trees)

The fixture has 46 people, 44 of them viewers. Of its 1,980 (viewer, person) pairs, 614 read by family, 4 of those "in
your family".

| Page | Raw, before and after | gzip, before and after | Bytes of viewers' elements a viewer | Cap |
|---|---|---|---|---|
| A person (the creator's) | 26,775 to 45,825 | 4,324 to 5,642 | 428 | 600 |
| Family tree | 105,704 to 134,628 | 7,614 to 8,727 | 657 | 1,200 |
| Everyone | 63,666 to 90,131 | 5,587 to 6,378 | 600 | 1,200 |
| Home | 20,742 to 32,666 | 4,851 to 5,400 | 271 | 400 |

With the viewers' elements taken out, every page of both made-up trees equals the build before this change but for
white space, the family stylesheet's name and the plain spans around the words above. In Chrome at 390 and 1440 px,
light and dark, no page overflows, and the welcome line's link is 44 px tall on phones.

## Consequences

- The host must pick each viewer's elements as the table says; until it does, everyone sees the creator's view.
- Each new viewer adds bytes to every page; the caps in `tests/test_family_viewers.py` are per viewer, so they hold as
  the family grows.
- The rules and their tests: [docs/invariants.md](../invariants.md), "Every relative's own place".
