# Licensed photos from Wikimedia Commons

Date: 2026-12-07
Status: accepted

## Context

The home page gained a few short highlights of Salem district: mangoes, steel, sago, Yercaud and the Mettur Dam. The
owner wanted a small photo beside each. The Mettur Dam keeps the owner's own picture; the others need photos the site
may reuse. Until now every picture on the public site came from the owner.

## Decision

The owner's rules for a photo the owner did not supply:

- Only from Wikimedia Commons, with the licence read on the file's Commons page: public domain or CC0 first, otherwise
  CC BY or CC BY-SA. Never a photo from a news site, a stock site, a search result or social media.
- No photo showing an identifiable person.
- Each CC BY or CC BY-SA photo is credited on the page as its licence asks: what it shows, linked to its Commons page,
  its author, and its licence, linked to the licence. A CC0 photo is linked to its Commons page with its licence, and
  its author is not named on the page. The credit says the photos were cropped and resized.
- Each file's author and licence are recorded in `REUSE.toml`, and the licence text is in `LICENSES/`.
- Each is converted to WebP with no metadata (the photo check), at thumbnail widths only: a 320 px square source, shown
  at 160 and 320 px, lazy, with alt text saying what it shows.
- When no suitable photo exists, the item has none; nothing is substituted.

## Consequences

- The four small photos add about 25 KB to a visit when the browser takes the 160 px files (a phone at 2x, or a
  desktop at 1x) and about 83 KB when it takes the 320 px ones.
- A CC BY-SA photo stays under CC BY-SA after cropping and resizing; the files in `site/src/assets/` carry that
  licence, not the repository's own.
- A new photo, or a different one, follows the same rules and gets its own `REUSE.toml` entry and credit.
