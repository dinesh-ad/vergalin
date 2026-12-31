<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="site/src/river/art/wordmark-on-dark.svg">
    <img src="site/src/river/art/wordmark-on-light.svg" alt="Vergalin" width="400" height="64">
  </picture>
</h1>

<p align="center">
  Of the roots. The family's genealogy and home on the web.<br>
  <span lang="ta">வேர்களின். எங்கள் குடும்பத்தின் வம்சாவளி.</span>
</p>

<p align="center">
  <a href="https://github.com/dinesh-ad/vergalin/actions/workflows/ci.yml"><img src="https://github.com/dinesh-ad/vergalin/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/dinesh-ad/vergalin/actions/workflows/deploy.yml"><img src="https://github.com/dinesh-ad/vergalin/actions/workflows/deploy.yml/badge.svg" alt="Deploy"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/dinesh-ad/vergalin"><img src="https://api.scorecard.dev/projects/github.com/dinesh-ad/vergalin/badge" alt="OpenSSF Scorecard"></a>
</p>

<p align="center">
  <a href="https://vergalin.com">Live site</a> ·
  <a href="https://vergalin.com/privacy">Privacy</a>
</p>

<p align="center">
  <img src="docs/images/home.webp" alt="The home page: the words Of the roots. on a dark green bank, a river running down beside them, and the Mettur Dam at dawn on the other bank; the river becomes roots over the Tamil word the name comes from" width="900">
</p>

## What this is

Vergalin, <span lang="ta">வேர்களின்</span>, means "of the roots". It is our family's genealogy. This repository holds
its website, vergalin.com:
what our name means, the land we come from, and the privacy policy of our two private backup apps, Vergalin Backup and
one for notes.
It shows no family: the family tree is on the family's private site, where relatives sign in. The site is built from
`site/`.

## What is on the site

- **In English, with Tamil names.** The site is in English; Tamil appears only where it is a name: Salem district
  and Tamil Nadu, where the family comes from, and the Tamil word the name Vergalin comes from
  ([why](docs/decisions/2026-12-05-an-english-site-with-tamil-names.md)).
- **The family tree is private.** The home page invites relatives to sign in on the family site to see it; the
  public site shows no tree, no name and no relationship
  ([why](docs/decisions/2026-12-05-a-general-public-site.md)).
- **The design.** A river comes down between two banks and becomes roots, over the Tamil word the name comes from. The
  name is drawn, its V made of two banks. The site follows the device's light or dark, works without a script, and is
  set in Arima, Mukta Malar and Tiro Tamil ([why](docs/decisions/2026-12-31-the-river-design.md)). The family's
  private site has the same design ([why](docs/decisions/2026-12-31-the-river-design-of-the-family-site.md)).

## Privacy by design

> [!NOTE]
> The public site shows no family: no tree, no name, no relationship.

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
[the design decision](docs/decisions/2026-12-31-the-river-design.md).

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
| `site/` | The site: Astro pages, components, styles and fonts |
| `deploy/` | The tool that previews and uploads the site |
| `scripts/`, `tests/` | The repository's checks and their tests |
| `docs/decisions/`, `docs/images/` | Why each decision was made; the pictures in this README |

The full map is in [CONTRIBUTING.md](CONTRIBUTING.md#map).

## Licence

All rights reserved: see [LICENSE](LICENSE). The fonts and a few files copied from other projects keep their own
licences, listed in [REUSE.toml](REUSE.toml). [Reporting a vulnerability](SECURITY.md).
