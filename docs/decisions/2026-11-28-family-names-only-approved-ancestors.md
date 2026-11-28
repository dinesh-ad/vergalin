# Family names: only approved ancestors

Date: 2026-11-28
Status: accepted

## Context

The site will show a family tree: the great-grandparents and grandparents who have died, each with a name, a Tamil
name, years and a photo. Until now `CONTRIBUTING.md` said never to write a family member's name, and nothing checked
it. This repository is public, and git keeps every committed name forever, in every copy. Photos carry their
location, the camera and often the author unless that is removed, and nothing published may hold such data, image
metadata included (engineering-practices §7A.1).

## Decision

We will allow a family name only where it is part of a deceased ancestor's name that the maintainer approved, and
refuse every image that still carries metadata:

- **Two lists, both outside the repository**, kept by the maintainer, one name per line:
  `~/.config/vergalin/family-names.txt`, every family name, which may be a link to a list the maintainer keeps for
  other family records, so there is one list of names; and `~/.config/vergalin/approved-ancestor-names.txt`, the
  ancestors approved for the site. Approval is the maintainer's own act on their machine, so no pull request can
  approve a name. `scripts/check-family-names.py` names the two paths in one place and never prints, copies or logs
  a name: a refusal says where, and masks every name in a path.
- **The rule:** a family name passes only inside a whole approved name. Text and names are compared after NFC
  normalisation and case folding, with any run of spaces, `-` or `_` between words, and only as whole words whose
  edges are not letters, marks or digits. Marks count because a Tamil vowel sign is one: with Python's `\w` alone a
  name would match inside a longer Tamil word.
- **When:** the staged files and paths at commit, the message at commit-msg, and every path, file and message of the
  history at push. The check fails closed when a list cannot be read or the family list is empty.
- **Not in CI:** CI has neither list, and a public repository's CI holds no such secret. The check's tests run in CI
  with made-up names.
- **Photos:** `scripts/check-photo-metadata.py` refuses a JPEG, PNG or WebP with any tag beyond its pixels' format,
  size and colour encoding and the EXIF orientation, or with data after the end of the image; it refuses other image
  formats. It runs at commit and in CI, with exiftool, which CI installs from the runner's package archive.
  `CONTRIBUTING.md` gives the exiftool command that strips a photo, and a test proves that command passes the check.

## Consequences

- A machine without the lists cannot commit here until the maintainer creates them.
- A name spelt differently from the list, or a relative missing from it, can still pass; review stays the last check.
- Approval is by name, not by person: an approved full name is allowed wherever it appears, also for a living
  relative with the same full name. A given name alone stays refused unless it is approved by itself.
- Names inside binary files are not read; the photo check removes the only text a photo carries.
- The stripping command also removes a photo's colour profile, so browsers show its colours as sRGB.
- A new image tag, for example from a new image tool, is refused until it is shown to describe only the pixels and is
  added to the check's allowed list.
