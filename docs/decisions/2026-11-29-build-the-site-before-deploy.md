# Build the site before it is deployed

Date: 2026-11-29
Status: accepted
Supersedes: the build-step line of [A static site served as files only](2026-11-27-static-site-served-as-assets-only.md),
the lines of [Deploy from a protected environment](2026-11-27-deploy-from-a-protected-environment.md) that upload
`public/` unbuilt, and [Ship a Tamil font subset](2026-11-27-ship-a-tamil-font-subset.md)

## Context

The new site in `site/` is built with Astro into plain files, and it replaces the hand-written `public/`. The first
decision kept the site free of a build step so that the deployed bytes were the reviewed bytes and the site could
outlast its tools. A build step changes both.

## Decision

- **The deploy builds the site.** Its build job installs `site/`'s tools from the lockfile and builds `site/dist`
  exactly as CI's Site job does, with no secret and no write permission. It checks the built files (the headers in
  the source and in the built copy, no script and no inline style, no image metadata) and makes the SBOM of
  `site/dist`. The attestations cover the built files, and the deploy uploads exactly the attested artifact; the job
  that holds the token never builds. `tests/test_deploy_workflow.py` keeps these properties.
- **`public/` is retired**, with its Tamil font subset and the script that made it; the site's fonts are those of
  [the site's design](2026-11-28-the-site-design.md). `_headers` moves to `site/public/`, which the build copies,
  and Astro's hashed files under `/_astro/` are cached for a year.
- **The site still outlasts its tools:**
  - the host keeps serving the last deployed plain files, with no code at request time and no maintenance;
  - the built site has no script, so a mirror of the live site is complete and can be put on any static host
    without our tools;
  - each deploy's attested artifact, the exact files that went live, can be downloaded from its run for 7 days.

## Consequences

- The deployed bytes are built from the reviewed source rather than being the reviewed bytes; the build provenance
  ties every live file to its commit and run.
- Seeing a change takes a build: the local preview serves `site/dist`.
- If the build tools stop working one day, the live files and any mirror stay complete; only a new build needs a
  working Node toolchain.
