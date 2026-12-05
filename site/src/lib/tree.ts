// The family tree from the tree file the build reads (TREE_DATA, family mode only: the public site shows no family,
// docs/decisions/2026-12-05-a-general-public-site.md): families named after their earliest known ancestor, each
// counted from Generation 1 and followed down the creator's line. On these cards the living are private: no name,
// years, gender or photo, only the creator's name. The tree page is in English;
// the home pages' preview shows two couples in either language. No card has a role word: gender shows by colour, ring
// shape and hidden words, and someone unnamed reads "<Name>'s partner", as in family mode.

import { getImage } from "astro:assets";
import { SITE_MODE } from "astro:env/server";
import data from "@tree-data";
import type { ImageMetadata } from "astro";
import type { Lang } from "../i18n";

const words = {
  en: {
    nameUnknown: "Name unknown",
    partnerOf: (name: string) => `${name}'s partner`,
    yearsUnknown: "Years unknown",
    range: (from: string, to: string) => `${from} to ${to}`,
    about: (years: string) => `About ${years}`,
    photoOf: (name: string) => `Photo of ${name}`,
    gender: { man: "man", woman: "woman", none: "gender not recorded" },
  },
  ta: {
    nameUnknown: "பெயர் தெரியவில்லை",
    partnerOf: null,
    yearsUnknown: "ஆண்டுகள் தெரியவில்லை",
    range: (from: string, to: string) => `${from} முதல் ${to} வரை`,
    about: (years: string) => years.replace(/\d+/g, "~$&"),
    photoOf: (name: string) => `${name} அவர்களின் படம்`,
    gender: { man: "ஆண்", woman: "பெண்", none: "பாலினம் பதிவில் இல்லை" },
  },
} as const;

interface Entry {
  id?: string;
  en?: string | null;
  ta?: string | null;
  gender?: string;
  born?: number | null;
  died?: number | null;
  approx?: boolean;
  photo?: string | null;
  living?: boolean;
  line?: boolean;
  creator?: boolean;
  family?: number;
  from?: string;
  birthOrder?: boolean;
  unnamed?: boolean;
  former?: boolean;
  consent?: boolean;
  partner?: Entry;
  children?: Entry[];
}

interface Family {
  id: string;
  title: string;
  note?: string;
  root?: Entry;
}

export interface Photo {
  src: string;
  width: number;
  height: number;
  alt: string;
}

export interface Person {
  name: string; // in the page's language, or "<Name>'s partner", or "Name unknown"
  initial: string; // the name's first letter, for the ring when there is no photo; empty with no name
  years: string;
  gender: "man" | "woman";
  genderWord: string; // hidden, in the page's language
  photo: Photo | null;
}

/** One card on the tree page. */
export type Card =
  | ({ kind: "deceased" } & Person)
  | {
      kind: "living";
      line: boolean;
      from: { href: string; title: string } | null;
      name: string | null; // family mode only
      born: number | null;
      former: boolean;
    }
  | { kind: "creator"; name: string; initial: string };

/** A child in a list, or a couple: one card, or two joined by the marriage sign. */
export interface Member {
  id: string | null;
  card: Card;
  partner: Card | null;
  family: number | null; // the living count of this person's own family, shown as a fold
}

export interface Generation {
  label: string;
  list: boolean; // an ordered list of children, or one couple
  members: Member[];
}

export interface FamilyView {
  id: string;
  title: string;
  note: string | null;
  generations: Generation[];
  join: { text: string; href: string } | null;
}

const tree = data.families as Family[];
// Family mode shows a living person's name and birth year, unless they are "unnamed"; public mode never does.
const FAMILY = SITE_MODE === "family";
const PARENTS = "dinesh-parents"; // the anchor of the couple where the families meet

// "photo": null keeps a person's photo private; "photo": "<id>.jpg" shows site/src/assets/photos/<id>.jpg.
const photos = import.meta.glob<{ default: ImageMetadata }>("../assets/photos/*.jpg", {
  eager: true,
});

function years(entry: Entry, lang: Lang): string {
  const w = words[lang];
  const known = [entry.born, entry.died].filter((year) => year != null).map(String);
  const text = known.length === 2 ? w.range(known[0] ?? "", known[1] ?? "") : known[0];
  if (text === undefined) return w.yearsUnknown;
  return entry.approx ? w.about(text) : text;
}

/** The first grapheme, so a Tamil letter keeps its vowel sign. */
function initial(name: string | null | undefined, lang: Lang): string {
  if (!name) return "";
  const first = new Intl.Segmenter(lang, { granularity: "grapheme" })
    .segment(name)
    [Symbol.iterator]()
    .next();
  return first.done ? "" : first.value.segment;
}

async function photo(entry: Entry, alt: string, size: number): Promise<Photo | null> {
  if (!entry.photo) return null;
  const file = photos[`../assets/photos/${entry.photo}`];
  if (file === undefined)
    throw new Error(`family-tree.json: ${entry.id} names a photo that is not there`);
  const image = await getImage({
    src: file.default,
    width: size,
    height: size,
    fit: "cover",
    format: "webp",
  });
  return { src: image.src, width: size, height: size, alt };
}

/** `of` is the person they are the partner of; a living person's name is never used for it. */
async function person(entry: Entry, lang: Lang, size: number, of?: Entry): Promise<Person> {
  const name = entry[lang] ?? null;
  const partner = of?.living ? null : (of?.[lang] ?? null);
  const shown = name ?? (partner && words[lang].partnerOf?.(partner)) ?? words[lang].nameUnknown;
  if (entry.gender !== "man" && entry.gender !== "woman")
    throw new Error(`family-tree.json: ${entry.id} has no gender man or woman`);
  return {
    name: shown,
    initial: initial(name, lang),
    years: years(entry, lang),
    gender: entry.gender,
    genderWord: words[lang].gender[entry.gender],
    photo: await photo(entry, words[lang].photoOf(shown), size),
  };
}

/** The person, their partner and all their descendants. */
function everyone(entry: Entry | undefined): Entry[] {
  if (entry === undefined) return [];
  return [entry, ...everyone(entry.partner), ...(entry.children ?? []).flatMap(everyone)];
}

/** The family's one child on Dinesh's line, whom another family's card points to with "from". */
function lineChild(id: string): Entry {
  const family = tree.find((f) => f.id === id);
  const line = family?.root?.children?.filter((child) => child.line) ?? [];
  if (family === undefined || line.length !== 1 || line[0]?.living !== true)
    throw new Error(`family-tree.json: "${id}" needs exactly one living child with "line": true`);
  return line[0];
}

async function card(entry: Entry, of?: Entry): Promise<Card> {
  if (entry.creator)
    return { kind: "creator", name: entry.en ?? "", initial: initial(entry.en, "en") };
  if (entry.living) {
    const from = entry.from ?? null;
    const source = from === null ? null : tree.find((f) => f.id === from);
    if (from !== null) lineChild(from);
    const named = FAMILY && !entry.unnamed && entry.en ? entry.en : null;
    return {
      kind: "living",
      line: entry.line === true || from !== null,
      from: source ? { href: `#${source.id}`, title: source.title } : null,
      name: named,
      born: named && entry.born ? entry.born : null,
      former: entry.former === true,
    };
  }
  const shown = await person(entry, "en", 96, of); // twice the ring, for sharp photos on dense screens
  return { kind: "deceased", ...shown };
}

/** The partner shown: a former partner only in family mode and only with their consent. */
function partnerOf(entry: Entry): Entry | null {
  const partner = entry.partner ?? null;
  return partner?.former && !(FAMILY && partner.consent) ? null : partner;
}

async function member(entry: Entry): Promise<Member> {
  const partner = partnerOf(entry);
  return {
    id: entry.line && partner?.from ? PARENTS : null,
    card: await card(entry, partner ?? undefined),
    partner: partner ? await card(partner, entry) : null,
    family: entry.living && entry.family ? entry.family : null,
  };
}

/** Each generation from the root down, following the one child on the line (or the only child). */
async function generations(root: Entry): Promise<Generation[]> {
  const out: Generation[] = [{ label: "Generation 1", list: false, members: [await member(root)] }];
  let parent = root;
  for (let number = 2; parent.children?.length; number++) {
    const children = parent.children;
    const only = children.length === 1 ? children[0] : undefined;
    if (only !== undefined && partnerOf(only) !== null) {
      out.push({
        label: `Generation ${number} · their child`,
        list: false,
        members: [await member(only)],
      });
      parent = only;
      continue;
    }
    const order = parent.birthOrder ? "their children, oldest first" : "their children";
    const members = await Promise.all(children.map(member));
    out.push({ label: `Generation ${number} · ${order}`, list: true, members });
    const next = children.find(
      (c) => c.line || (c.creator && c.children) || c.children?.some((k) => k.creator),
    );
    if (next?.children === undefined) break;
    parent = next;
  }
  return out;
}

/** The tree page's families, in English, in the data's order. */
export async function families(): Promise<FamilyView[]> {
  return Promise.all(
    tree.map(async (family) => {
      // A family whose line child marries into another family joins it at Dinesh's parents.
      const joins = tree.find((other) => everyone(other.root).some((e) => e.from === family.id));
      return {
        id: family.id,
        title: family.title,
        note: family.note ?? null,
        generations: family.root ? await generations(family.root) : [],
        join: joins
          ? { text: `Joins ${joins.title} at Dinesh's parents`, href: `#${PARENTS}` }
          : null,
      };
    }),
  );
}

/** The home page's preview: Generations 2 and 3 of the first family, two couples in the page's language. */
export async function preview(lang: Lang, photoSize: number): Promise<Person[][]> {
  const second = tree[0]?.root?.children?.[0];
  const third = second?.children?.[0];
  const couples = [second, third].map((entry) => {
    if (entry?.partner === undefined)
      throw new Error("family-tree.json: the preview needs two couples");
    return Promise.all([
      person(entry, lang, photoSize, entry.partner),
      person(entry.partner, lang, photoSize, entry),
    ]);
  });
  return Promise.all(couples);
}
