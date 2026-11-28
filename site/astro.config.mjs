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
  vite: { plugins: [tailwindcss()] },
});
