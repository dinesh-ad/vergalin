// The languages, the address of each page in each, and the words every page shares.
export type Lang = "en" | "ta";
export type Page = "/" | "/family-tree" | "/privacy";

export const other = (lang: Lang): Lang => (lang === "en" ? "ta" : "en");

/** A page that has only an English copy: the family tree. /ta/family-tree redirects to it (public/_redirects). */
export const englishOnly = (page: Page): boolean => page === "/family-tree";

/** The page's address in that language, never with a trailing slash; an English-only page's own address. */
export function url(lang: Lang, page: Page, anchor = ""): string {
  const path = lang === "en" || englishOnly(page) ? page : page === "/" ? "/ta" : `/ta${page}`;
  return anchor ? `${path}#${anchor}` : path;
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
    language: "Language",
    gather:
      "Through the year we celebrate together: the harvest, the new year, and the festivals of everyone around us.",
    copyright: "© 2026 The Vergalin family",
    privacy: "Privacy",
    backup: "Vergalin Backup",
  },
  ta: {
    logoAlt: "Vergalin சின்னம்: பச்சை இலைகளும் பொன்னிற வேர்களும் கொண்ட ஒரு மரம்",
    nav: "தள வழிசெலுத்தல்",
    menu: "மெனு",
    skip: "உள்ளடக்கத்திற்குச் செல்ல",
    pages: "எல்லாப் பக்கங்களும்",
    home: "முகப்பு",
    top: "மேலே செல்ல",
    name: "எங்கள் பெயர்",
    place: "நாங்கள் வந்த இடம்",
    tree: "குடும்ப மரம்",
    language: "மொழி",
    gather:
      "அறுவடைத் திருநாள், புத்தாண்டு, சுற்றியுள்ள அனைவரின் பண்டிகைகள் என ஆண்டுதோறும் நாங்கள் ஒன்றாகக் கொண்டாடுகிறோம்.",
    copyright: "© 2026 வேர்களின் குடும்பம்",
    privacy: "தனியுரிமை",
    backup: "Vergalin Backup",
  },
} as const;
