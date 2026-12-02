<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="site/public/logo-on-dark.svg">
    <img src="site/public/logo.svg" alt="The Vergalin logo: a tree with green leaves and golden roots" width="94" height="96">
  </picture>
</p>

<h1 align="center">Vergalin</h1>

<p align="center">
  Of the roots. The family's genealogy and home on the web, in English and Tamil.<br>
  <span lang="ta">வேர்களின். எங்கள் குடும்பத்தின் வம்சாவளி.</span>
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
  <img src="docs/images/home.webp" alt="The home page: the embossed title Of the roots. beside the gold tree logo on a large frosted glass card, over soft peach and green light with a clay sphere and thin white curves, under the floating glass header with the VERGALIN wordmark" width="900">
</p>

<table>
  <tr>
    <td width="70%"><img src="docs/images/family-tree.webp" alt="The family tree page on a computer: Vahuran's family and Chinnathambi's family side by side, each a gold thread of numbered generations with couples joined by two interlocking rings, private cards for living family, and the gold creator card"></td>
    <td width="30%"><img src="docs/images/family-tree-phone.webp" alt="The family tree on a phone: the one-row header, the title, a bar of two family links, and Vahuran's family down a gold thread"></td>
  </tr>
  <tr>
    <td>The family tree: each family counted from its earliest known ancestor, down the line to the creator.</td>
    <td>The same page on a phone, where it is built first.</td>
  </tr>
</table>

## What this is

Vergalin, வேர்களின், means "of the roots". It is our family's genealogy.
<span lang="ta">இது எங்கள் குடும்பத்தின் வம்சாவளியைச் சொல்லும் தளம்.</span> This repository holds its website, vergalin.com:
who we are, the land we come from, the ancestors who came before us, and the privacy policy of Vergalin Backup, the
family's private backup tool. The site is built from `site/`.

## What is on the site

- **Two languages.** Every page is in English at `/` and in Tamil at `/ta`, with a switch in the header.
- **The family tree.** Our deceased ancestors by generation, each card with the person's name and years;
  colour, ring shape and hidden words tell a man from a woman. Each person has a photo switch: a photo shows only when their entry names it.
- **The design.** The family's gold tree logo, traced from our own artwork, on a glass card over soft light, under a
  floating glass header with the VERGALIN wordmark. The glass follows written rules: only a few floating elements,
  readable labels, and solid for visitors who turn transparency down or contrast up. Set in Lora (as Vergalin
  Heading), Source Sans 3 (as Vergalin Text), Cinzel for the wordmark (as Vergalin Wordmark) and Noto Serif Tamil.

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
  OM --> BD["Build: the site, its checks and SBOM"]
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
| `site/` | The site: Astro pages, components, styles, fonts and the public family tree data |
| `deploy/` | The tool that previews and uploads the site |
| `scripts/`, `tests/` | The repository's checks and their tests |
| `docs/decisions/`, `docs/images/` | Why each decision was made; the pictures in this README |

The full map is in [CONTRIBUTING.md](CONTRIBUTING.md#map).

## Licence

All rights reserved: see [LICENSE](LICENSE). The fonts and a few files copied from other projects keep their own
licences, listed in [REUSE.toml](REUSE.toml). [Reporting a vulnerability](SECURITY.md).
