# The infinity sign joins two partners

Date: 2026-12-05
Status: accepted; its note on a later Tamil tree page is superseded by [An English site, with Tamil only for names and places](2026-12-05-an-english-site-with-tamil-names.md)
Supersedes: in [Genealogy, the creator, no role words, and the locked hearts](2026-12-02-genealogy-creator-and-locked-hearts.md),
the couple sign (the two locked hearts)

## Context

The two locked hearts drew each crossing as a gap in the strand below, and below 24 px those gaps closed. The maintainer
chose an infinity sign wherever a couple is joined, and asked that no "forever" sign sit beside a partnership that
ended.

## Decision

- **The sign is an infinity sign.** The maintainer's reasons:
  - Genealogy's own sign for "married" is two linked rings (oo, and ⚭, U+26AD), and the infinity sign has long stood
    in for it: "The Infinity symbol has been used as a single-character stand-in for the marriage symbol"
    ([Genealogy symbols](https://tamurajones.net/GenealogySymbols.xhtml), read 2026-12-05). In typed text the same
    page recommends ⚭ over ∞; here the sign is drawn, not typed.
  - It is one clean stroke that stays sharp at 24 px and below, where the hearts' crossing gaps closed.
  - The family reads it at once as "joined for good".
- **The drawing is original and plain.** It is the lemniscate of Bernoulli, `x = a cos t / (1 + sin² t)` and
  `y = a sin t cos t / (1 + sin² t)`, with `a = 10`, centred on a 24 x 24 grid (x from 2 to 22).
  - **Sampling:** the curve is sampled 32 times and joined into one smooth closed path (Catmull-Rom curves as cubic
    Béziers, rounded to 0.01).
  - **Stroke:** 2 px, round caps and joins, the text colour.
  - **Not traced:** it copies no icon set. A plain mathematical curve, symmetric on both axes, is like no company's
    logo.
  - **Stretched 1.3 times in height.** The pure curve is about 7 units tall in 24. At 16 px it left only 2 fully clear
    pixels across the middle of each loop. Stretched 1.3 times, as the typed ∞ is taller than the lemniscate, it
    leaves 4, between crisp strokes.
  - **Checked by eye** in headless Chrome at 16, 20, 24 and 32 px, in light, dark and forced colours, before and
    after the stretch.
- **A former partner** (family mode, shown only with their consent) gets the same sign, open at the top of the right
  loop: a break about 4 units wide after the round caps. It is genealogy's "rings divided" (o|o, ⚮). The same page
  lists "Infinity Negated with Vertical Bar (⧞, U+29DE)" among the stand-ins for divorce. The visible "Former partner"
  words stay.
- **For screen readers:** beside a couple the sign is decoration (`aria-hidden`), and the list around the two people
  says "Couple". In the key it is an image:
  - the key names it "Infinity sign" and reads "joins two partners";
  - family mode adds "Infinity sign with a break", "joins two former partners", only when a former partner is on the
    tree.
- **No Tamil key exists.** The tree pages are English only (`/ta/family-tree` goes to `/family-tree`), and the home
  preview shows no sign, so no Tamil words change. For a later Tamil tree page:
  - Tamil Wikipedia's article for the infinity symbol is முடிவிலி குறியீடு;
  - for infinity itself it is முடிவிலி: "முடிவிலி (Infinity, குறியீடு: ∞)";
  - both were read 2026-12-05;
  - with the written sandhi the first is முடிவிலிக் குறியீடு. The maintainer chooses.

## Consequences

- One component, `MarriageSign.astro`, with `ended` for a partnership that ended. Each `<svg>` says
  `data-sign="infinity"` or `data-sign="ended"`.
- The public build changes only in `family-tree.html`. The two tree pictures in `docs/images/` are remade.
- `tests/test_build_settings.py` checks:
  - one smooth path in the text colour;
  - the key's name;
  - no hearts;
  - the broken sign beside the former partner only.
