<p align="center">
  <img src="docs/images/readme-logo.svg" alt="The Vergalin logo: a tree on the Kaveri whose reflection is its roots" width="96" height="96">
</p>

<h1 align="center">Vergalin</h1>

<p align="center">
  Of the roots. The family's home on the web, in English and Tamil.<br>
  வேர்களின்
</p>

<p align="center">
  <a href="https://github.com/dinesh-ad/vergalin/actions/workflows/ci.yml"><img src="https://github.com/dinesh-ad/vergalin/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/dinesh-ad/vergalin/actions/workflows/deploy.yml"><img src="https://github.com/dinesh-ad/vergalin/actions/workflows/deploy.yml/badge.svg" alt="Deploy"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/dinesh-ad/vergalin"><img src="https://api.scorecard.dev/projects/github.com/dinesh-ad/vergalin/badge" alt="OpenSSF Scorecard"></a>
</p>

<p align="center">
  <a href="https://vergalin.com">Live site</a> ·
  <a href="https://vergalin.com/family-tree">Family tree</a> ·
  <a href="https://vergalin.com/ta" lang="ta">தமிழ்</a> ·
  <a href="https://vergalin.com/privacy">Privacy</a>
</p>

<p align="center">
  <img src="docs/images/home.webp" alt="The home page: the title Of the roots. beside the logo on a frosted glass card, over soft green, gold and red light, with the floating glass header above" width="900">
</p>

<table>
  <tr>
    <td width="70%"><img src="docs/images/family-tree.webp" alt="The family tree page: four generations of cards, each with a name, the person's role and years, and private cards for living family"></td>
    <td width="30%"><img src="docs/images/family-tree-ta-phone.webp" alt="The family tree in Tamil on a phone: generation headings in Tamil and full-width cards with Tamil names"></td>
  </tr>
  <tr>
    <td>The family tree, generations counted from the earliest ancestors we know.</td>
    <td>The same tree in Tamil, on a phone.</td>
  </tr>
</table>

## What this is

Vergalin, வேர்களின், means "of the roots". This repository holds our family's website, vergalin.com: who we are, the
land we come from, the ancestors who came before us, and the privacy policy of Vergalin Backup, the family's private
backup tool. The new site is in `site/`; until the deploy switches to it, the live site is still `public/`.

## What is on the site

- **Two languages.** Every page is in English at `/` and in Tamil at `/ta`, with a switch in the header.
- **The family tree.** Our deceased ancestors by generation, each card with the person's name, their role (husband,
  wife, son or daughter) and their years. Each person has a photo switch: a photo shows only when their entry names it.
- **The design.** A floating frosted-glass header and logo card over soft light in the colours of the Kaveri, turmeric
  and temple red, set in Lora (as Vergalin Heading), Source Sans 3 (as Vergalin Text) and Noto Serif Tamil.

## Privacy by design

> [!NOTE]
> Living family are never shown on the public site.

- The living appear only as a count of private cards, with no name, year or photo.
- A names guard refuses any family name in a file, a path or a commit, unless it is an approved ancestor's.
- Every photo has its location, camera and other metadata stripped before it is added, and a check refuses any that
  remain. A photo we keep private is never in this repository.
- The pages run no scripts and make no requests to other sites.

## How it is built

Astro renders every page to static HTML and CSS at build time, with no JavaScript. The fonts are subsets hosted on the
site itself. Every deployed file carries build provenance and an SBOM attestation, so anyone can check it.

```mermaid
flowchart LR
  PR[Pull request] --> CK["Checks: hooks, Python, site build,<br/>secret scan, links, dependency age, CodeQL"]
  CK --> OM[Maintainer approves and merges]
  OM --> BD["Build: checks and SBOM"]
  BD --> AT["Attest: provenance and SBOM"]
  AT --> DP["Deploy from a protected<br/>environment"]
  DP --> SH[The host, files only]
  SH --> LIVE["vergalin.com"]
```

Why: [the static-site decision](docs/decisions/2026-11-27-static-site-served-as-assets-only.md),
[the deploy decision](docs/decisions/2026-11-27-deploy-from-a-protected-environment.md) and
[the design decision](docs/decisions/2026-11-28-the-site-design.md).

## Getting started

Node 24 with corepack (`.nvmrc`):

```sh
cd site
corepack pnpm install --frozen-lockfile
corepack pnpm run build     # into site/dist/
corepack pnpm run preview   # http://localhost:4321, without the host's headers
```

The checks, the hooks and everything else are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Repository map

| Path | Holds |
|---|---|
| `site/` | The new site: Astro pages, components, styles, fonts and the public family tree data |
| `public/` | Today's live site, until the deploy switches to `site/` |
| `deploy/` | The tool that previews and uploads the site |
| `scripts/`, `tests/` | The repository's checks and their tests |
| `docs/decisions/`, `docs/images/` | Why each decision was made; the pictures in this README |

The full map is in [CONTRIBUTING.md](CONTRIBUTING.md#map).

## Licence

All rights reserved: see [LICENSE](LICENSE). The fonts and a few files copied from other projects keep their own
licences, listed in [REUSE.toml](REUSE.toml). [Reporting a vulnerability](SECURITY.md).
