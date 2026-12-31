// Static files only: every page is HTML at build time, with no client script (no island has a client directive).
import { copyFileSync, existsSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig, envField } from "astro/config";

// The tree the build reads, family mode only: TREE_DATA, a path from the folder the build runs in. The public site
// shows no family and reads no tree (docs/decisions/2026-12-05-a-general-public-site.md). The config reads it through
// process.env, as config files must (docs/decisions/2026-11-29-tree-build-settings.md).
const family = process.env.SITE_MODE === "family";
const treeData = process.env.TREE_DATA === undefined ? undefined : resolve(process.env.TREE_DATA);
if (treeData !== undefined && !existsSync(treeData)) {
  throw new Error(`TREE_DATA: there is no tree file at ${treeData}`);
}
if (family && treeData === undefined) throw new Error("TREE_DATA: family mode needs a tree file");

// Family mode's five sign-in pages, in src/family/ and outside src/pages/, so a public build never has them
// (docs/decisions/2026-11-29-family-sign-in-pages.md). The env schema below still checks the value.
// Family mode's tree pages are there too: the tree, every branch open, a page per person by id, and everyone by name and
// by family (docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md); the public site has no tree page.
const familyPages = {
  name: "family-pages",
  hooks: {
    "astro:config:setup": ({ injectRoute }) => {
      if (process.env.SITE_MODE !== "family") return;
      for (const page of ["sign-in", "not-allowed", "sign-in-failed", "sign-out", "signed-out"]) {
        injectRoute({ pattern: `/auth/${page}`, entrypoint: `./src/family/${page}.astro` });
      }
      injectRoute({ pattern: "/family-tree", entrypoint: "./src/family/tree.astro" });
      injectRoute({ pattern: "/family-tree/all", entrypoint: "./src/family/tree-all.astro" });
      injectRoute({ pattern: "/people", entrypoint: "./src/family/people.astro" });
      injectRoute({ pattern: "/families", entrypoint: "./src/family/families.astro" });
      injectRoute({ pattern: "/people/[id]", entrypoint: "./src/family/person.astro" });
    },
  },
};

// Both sites have one look, the river's, in src/river/. The family site's home page and frame wrap the shared ones and add
// what is its own (docs/decisions/2026-12-31-the-river-design-of-the-family-site.md); nothing in src/river/ imports from
// src/family/, so the public build holds none of it.
const own = (shared, wrapped) => new URL(family ? wrapped : shared, import.meta.url).pathname;

// The host's two files, and the family site's own font. A build copies its publicDir, src/river/public/, as it is: the
// fonts of both sites and their licences. The rest lies in public/: _headers, and the public site's _redirects, which
// sends the old tree addresses to the family site; the family site serves the tree itself, so its build writes its own
// lines. Only the family site shows people's Tamil names, so only its build takes the font that holds every Tamil letter.
const hostFiles = {
  name: "host-files",
  hooks: {
    "astro:build:done": ({ dir }) => {
      const copy = (file) =>
        copyFileSync(new URL(`public/${file}`, import.meta.url), new URL(file, dir));
      copy("_headers");
      if (!family) {
        copy("_redirects");
        return;
      }
      copy("fonts/noto-serif-tamil-v2.004-tamil.woff2");
      copy("fonts/noto-serif-tamil-v2.004-OFL.txt");
      writeFileSync(
        new URL("_redirects", dir),
        "# The family tree has only an English page; its old Tamil address goes there.\n/ta/family-tree /family-tree 301\n" +
          "# The site is in English: the old Tamil pages' addresses go to the English pages.\n/ta / 301\n/ta/privacy /privacy 301\n",
      );
    },
  },
};

export default defineConfig({
  site: "https://vergalin.com",
  output: "static",
  publicDir: "./src/river/public",
  // /privacy and /ta keep the form of today's addresses: the host serves privacy.html and ta.html without a slash.
  trailingSlash: "never",
  build: { format: "file", inlineStylesheets: "never" },
  devToolbar: { enabled: false },
  integrations: [familyPages, hostFiles],
  // SITE_MODE: "public" (the default, what this repository deploys) or "family" (living people's names and birth
  // years, and noindex on every page). Any other value fails the build.
  env: {
    schema: {
      SITE_MODE: envField.enum({
        context: "server",
        access: "public",
        values: ["public", "family"],
        default: "public",
      }),
    },
  },
  vite: {
    resolve: {
      alias: {
        // Public mode imports no tree, so the alias then points at nothing.
        "@tree-data": treeData ?? "/no-tree-in-a-public-build.json",
        "@home": own("src/river/Home.astro", "src/family/Home.astro"),
        "@page": own("src/river/Page.astro", "src/family/Page.astro"),
      },
    },
    // The oldest browsers the stylesheets are written for; a change here changes the public site's stylesheet.
    build: { cssTarget: ["chrome111", "edge111", "firefox128", "safari16.4"] },
  },
});
