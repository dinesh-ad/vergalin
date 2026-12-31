// Static files only: every page is HTML at build time, with no client script (no island has a client directive).
import { copyFileSync, existsSync, writeFileSync } from "node:fs";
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
  },
};

// The two looks: the public site's river (docs/decisions/2026-12-31-the-river-design.md) in src/river/, and the family
// site's own in src/components/ and src/layouts/. Each mode takes its home page, its frame with the stylesheet, and its
// icons from its own look, so neither build holds a file of the other's.
const look = (river, own) => new URL(family ? own : river, import.meta.url).pathname;

// The host's two files. A build copies its publicDir as it is: the family site's is public/, the public site's holds
// only its fonts and their licences and takes _headers and _redirects from public/. That _redirects sends the old tree
// addresses to the family site; the family site serves the tree itself, so its build writes its own lines.
const hostFiles = {
  name: "host-files",
  hooks: {
    "astro:build:done": ({ dir }) => {
      if (family) {
        writeFileSync(
          new URL("_redirects", dir),
          "# The family tree has only an English page; its old Tamil address goes there.\n/ta/family-tree /family-tree 301\n" +
            "# The site is in English: the old Tamil pages' addresses go to the English pages.\n/ta / 301\n/ta/privacy /privacy 301\n",
        );
        return;
      }
      for (const file of ["_headers", "_redirects"]) {
        copyFileSync(new URL(`public/${file}`, import.meta.url), new URL(file, dir));
      }
    },
  },
};

export default defineConfig({
  site: "https://vergalin.com",
  output: "static",
  publicDir: family ? "./public" : "./src/river/public",
  // /privacy and /ta keep the form of today's addresses: the host serves privacy.html and ta.html without a slash.
  trailingSlash: "never",
  build: { format: "file", inlineStylesheets: "never" },
  devToolbar: { enabled: false },
  integrations: [signInPages, hostFiles],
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
        "@home": look("src/river/Home.astro", "src/components/Home.astro"),
        "@page": look("src/river/Page.astro", "src/layouts/Page.astro"),
        "@icons": look("src/river/icons.ts", "src/lib/icons.ts"),
      },
    },
    // Tailwind 4's own browser floor, so the minifier keeps the -webkit-backdrop-filter that Safari before 18 needs.
    build: { cssTarget: ["chrome111", "edge111", "firefox128", "safari16.4"] },
  },
});
