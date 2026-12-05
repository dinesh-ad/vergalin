// Static files only: every page is HTML at build time, with no client script (no island has a client directive).
import { existsSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import tailwindcss from "@tailwindcss/vite";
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
// Family mode's tree pages are there too: the tree, every branch open, a page per person by id, and everyone in one
// list (docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md); the public site has no tree page.
const signInPages = {
  name: "family-sign-in-pages",
  hooks: {
    "astro:config:setup": ({ injectRoute }) => {
      if (process.env.SITE_MODE !== "family") return;
      for (const page of ["sign-in", "not-allowed", "sign-in-failed", "sign-out", "signed-out"]) {
        injectRoute({ pattern: `/auth/${page}`, entrypoint: `./src/family/${page}.astro` });
      }
      injectRoute({ pattern: "/family-tree", entrypoint: "./src/pages/_family-tree.astro" });
      injectRoute({ pattern: "/family-tree/all", entrypoint: "./src/family/tree-all.astro" });
      injectRoute({ pattern: "/people", entrypoint: "./src/family/people.astro" });
      injectRoute({ pattern: "/people/[id]", entrypoint: "./src/family/person.astro" });
    },
    // public/_redirects sends the public site's old tree addresses to the family site; the family site serves the tree
    // itself, so its build writes its own lines: the old Tamil addresses go to the English pages.
    "astro:build:done": ({ dir }) => {
      if (process.env.SITE_MODE !== "family") return;
      writeFileSync(
        new URL("_redirects", dir),
        "# The family tree has only an English page; its old Tamil address goes there.\n/ta/family-tree /family-tree 301\n" +
          "# The site is in English: the old Tamil pages' addresses go to the English pages.\n/ta / 301\n/ta/privacy /privacy 301\n",
      );
    },
  },
};

// The home page's family tree section, chosen by mode, so a public page never imports the tree: family mode's preview,
// or the public site's invitation to sign in on the family site.
const homeTree = new URL(
  family ? "src/components/HomeTree.astro" : "src/components/HomeInvitation.astro",
  import.meta.url,
).pathname;

// The colour scheme switch, family mode only: the public site follows the device and holds no form, so a public page
// gets a component that writes nothing (docs/decisions/2026-12-01-space-glass-and-two-schemes.md).
const schemeSwitch = new URL(
  process.env.SITE_MODE === "family"
    ? "src/family/SchemeSwitch.astro"
    : "src/components/NoSchemeSwitch.astro",
  import.meta.url,
).pathname;

// The home page's welcome for a signed-in relative, family mode only, the same way
// (docs/decisions/2026-12-02-every-relative-sees-the-tree-from-their-own-place.md).
const viewerWelcome = new URL(
  process.env.SITE_MODE === "family"
    ? "src/family/ViewerWelcome.astro"
    : "src/components/NoViewerWelcome.astro",
  import.meta.url,
).pathname;

export default defineConfig({
  site: "https://vergalin.com",
  output: "static",
  // /privacy and /ta keep the form of today's addresses: the host serves privacy.html and ta.html without a slash.
  trailingSlash: "never",
  build: { format: "file", inlineStylesheets: "never" },
  devToolbar: { enabled: false },
  integrations: [signInPages],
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
    plugins: [tailwindcss()],
    resolve: {
      alias: {
        // Public mode imports no tree, so the alias then points at nothing.
        "@tree-data": treeData ?? "/no-tree-in-a-public-build.json",
        "@home-tree": homeTree,
        "@scheme-switch": schemeSwitch,
        "@viewer-welcome": viewerWelcome,
      },
    },
    // Tailwind 4's own browser floor, so the minifier keeps the -webkit-backdrop-filter that Safari before 18 needs.
    build: { cssTarget: ["chrome111", "edge111", "firefox128", "safari16.4"] },
  },
});
