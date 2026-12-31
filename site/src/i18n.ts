// The site's language, the address of each page, and the words every page shares. The site is in English; Tamil is
// shown only where it is a name, inside lang="ta" (docs/decisions/2026-12-05-an-english-site-with-tamil-names.md).
// The old Tamil addresses redirect to the English pages (public/_redirects).
export type Lang = "en";
export type Page = "/" | "/family-tree" | "/privacy";

/** The page's address, never with a trailing slash. */
export function url(_lang: Lang, page: Page, anchor = ""): string {
  return anchor ? `${page}#${anchor}` : page;
}

export const layout = {
  en: {
    logoAlt: "The Vergalin logo: a tree with green leaves and golden roots",
    nav: "Site",
    menu: "Menu",
    skip: "Skip to content",
    pages: "All pages",
    home: "Home",
    top: "Back to top",
    name: "Our name",
    place: "Where we come from",
    tree: "Family tree",
    gather:
      "Through the year we celebrate together: the harvest, the new year, and the festivals of everyone around us.",
    copyright: "© 2026 The Vergalin family",
    privacy: "Privacy",
    privacyPolicy: "Privacy policy",
    backup: "Vergalin Backup",
  },
} as const;
