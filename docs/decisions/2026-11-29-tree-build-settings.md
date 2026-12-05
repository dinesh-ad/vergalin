# Two build settings for the tree

Date: 2026-11-29
Status: accepted; its default tree file is superseded by [A general public site](2026-12-05-a-general-public-site.md): `TREE_DATA` is family mode's only, and required there

## Context

The tree page is built from one data file, and every living person on it is a private card. The same code should be
able to build a tree file with living people's names for family members, without a second copy of the code and
without loosening anything this repository publishes.

## Decision

- **`TREE_DATA`** names the tree file; by default it is `site/src/data/family-tree.json`. `site/astro.config.mjs`
  resolves it to an absolute path and fails the build when the file is missing. A Vite alias, `@tree-data`, points
  at it, and `site/src/lib/tree.ts` imports the alias. Vite's alias replaces the import, and its docs say "When
  aliasing to file system paths, always use absolute paths."
  ([resolve.alias](https://vite.dev/config/shared-options.html#resolve-alias), read 2026-11-29). `tsconfig.json` maps
  the alias to the default file, so the types stay checked.
- **`SITE_MODE`** is `public` or `family`, declared in the config's typed env schema as an `envField.enum` with the
  default `public`, a public server variable. The tree code and the page layout read it from `astro:env/server`. An
  unknown value fails the build, because Astro validates the schema where the variable is used.

  The config itself reads `TREE_DATA` through `process.env`, as Astro asks: "you cannot use import.meta.env in
  astro.config.mjs" ([Environment variables](https://docs.astro.build/en/guides/environment-variables/), read
  2026-11-29). The same guide documents `envField.enum` with `values` and `default`.
- **Family mode** shows a living person's name and birth year, keeps an `"unnamed": true` person private, shows a
  former partner only with consent, lets the keeper have a partner and children, and marks every page
  `noindex, nofollow`. Nothing else changes: the same pages, routes and design.
- **Public mode is unchanged.** With the defaults, the built site is byte for byte the same as before this change
  (all 22 files compared). The public data's rules and `tests/test_family_tree.py` still apply to this repository's
  own tree file only.
- **Tests:** `tests/test_build_settings.py` builds a made-up tree in each mode and checks both failures. The builds
  take about 7 seconds together, so they run in CI's Site job and not in the default pytest run.

## Consequences

- A tree file other than this repository's own is never checked by this repository's data guard; whoever builds
  with one is responsible for its contents.
- A new kind of entry field needs a test in both modes.
