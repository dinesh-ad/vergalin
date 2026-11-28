// Static files only: every page is HTML at build time, with no client script (no island has a client directive).
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://vergalin.com",
  output: "static",
  // /privacy and /ta keep the form of today's addresses: the host serves privacy.html and ta.html without a slash.
  trailingSlash: "never",
  build: { format: "file", inlineStylesheets: "never" },
  devToolbar: { enabled: false },
  vite: {
    plugins: [tailwindcss()],
    // Tailwind 4's own browser floor, so the minifier keeps the -webkit-backdrop-filter that Safari before 18 needs.
    build: { cssTarget: ["chrome111", "edge111", "firefox128", "safari16.4"] },
  },
});
