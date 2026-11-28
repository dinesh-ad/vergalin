// The family tree from src/data/family-tree.json, in either language: the deceased ancestors by generation, and
// for the living only a count. Generations are counted from the earliest known ancestors, as descendant
// genealogies number them, and each card's word comes from the person's own role, never from anyone's point of
// view. The tree page and the home page's preview both read it from here.

import { getImage } from "astro:assets";
import type { ImageMetadata } from "astro";
import data from "../data/family-tree.json";
import { type Lang, other } from "../i18n";

const ordinals = {
  en: [
    "First",
    "Second",
    "Third",
    "Fourth",
    "Fifth",
    "Sixth",
    "Seventh",
    "Eighth",
    "Ninth",
    "Tenth",
  ],
  ta: ["முதல்", "இரண்டாம்", "மூன்றாம்", "நான்காம்", "ஐந்தாம்", "ஆறாம்", "ஏழாம்", "எட்டாம்", "ஒன்பதாம்", "பத்தாம்"],
} as const;

export const words = {
  en: {
    title: "The ones who came before",
    description: "The Vergalin family tree: the ancestors who have passed away, by generation.",
    eyebrow: "Family tree · public view",
    counted: "Generations are counted from the earliest ancestors we know.",
    keyLabel: "Key",
    man: "Man",
    woman: "Woman",
    living: "Living, kept private",
    note: "Living family are not shown here. Years marked ~ are estimates.",
    generation: (ordinal: string) => `${ordinal} generation`,
    roles: { partner: ["husband", "wife"], child: ["son", "daughter"] },
    nameUnknown: "Name unknown",
    yearsUnknown: "Years unknown",
    range: (from: string, to: string) => `${from} to ${to}`,
    photoOf: (name: string) => `Photo of ${name}`,
  },
  ta: {
    title: "எங்களுக்கு முன் வந்தவர்கள்",
    description: "வேர்களின் குடும்ப மரம்: மறைந்த முன்னோர், தலைமுறை வாரியாக.",
    eyebrow: "குடும்ப மரம் · பொதுப் பார்வை",
    counted: "எங்களுக்குத் தெரிந்த முதல் முன்னோர்களிலிருந்து தலைமுறைகள் எண்ணப்படுகின்றன.",
    keyLabel: "குறிப்பு",
    man: "ஆண்",
    woman: "பெண்",
    living: "உயிருடன் உள்ளவர், விவரங்கள் தனிப்பட்டவை",
    note: "உயிருடன் உள்ள குடும்பத்தினர் இங்கே காட்டப்படவில்லை. ~ குறியிட்ட ஆண்டுகள் தோராயமானவை.",
    generation: (ordinal: string) => `${ordinal} தலைமுறை`,
    roles: { partner: ["கணவர்", "மனைவி"], child: ["மகன்", "மகள்"] },
    nameUnknown: "பெயர் தெரியவில்லை",
    yearsUnknown: "ஆண்டுகள் தெரியவில்லை",
    range: (from: string, to: string) => `${from} முதல் ${to} வரை`,
    photoOf: (name: string) => `${name} அவர்களின் படம்`,
  },
} as const;

interface Entry {
  id: string;
  en: string | null;
  ta: string | null;
  gender: string;
  role: string;
  born: number | null;
  died: number | null;
  approx: boolean;
  photo: string | null;
}

export interface Photo {
  src: string;
  width: number;
  height: number;
  alt: string;
}

export interface Person {
  name: string; // in the page's language, or "Name unknown"
  initial: string; // the name's first letter, for the ring when there is no photo; empty with no name
  otherName: string | null; // in the other language, when known
  role: string;
  years: string;
  gender: "man" | "woman";
  photo: Photo | null;
}

// "photo": null keeps a person's photo private; "photo": "<id>.jpg" shows site/src/assets/photos/<id>.jpg.
const photos = import.meta.glob<{ default: ImageMetadata }>("../assets/photos/*.jpg", {
  eager: true,
});

function years(entry: Entry, lang: Lang): string {
  const mark = entry.approx ? "~" : "";
  const known = [entry.born, entry.died].filter((year) => year !== null).map((year) => mark + year);
  if (known.length === 2) return words[lang].range(known[0] ?? "", known[1] ?? "");
  return known[0] ?? words[lang].yearsUnknown;
}

/** The first grapheme, so a Tamil letter keeps its vowel sign. */
function initial(name: string | null, lang: Lang): string {
  if (name === null) return "";
  const first = new Intl.Segmenter(lang, { granularity: "grapheme" })
    .segment(name)
    [Symbol.iterator]()
    .next();
  return first.done ? "" : first.value.segment;
}

async function photo(entry: Entry, alt: string, size: number): Promise<Photo | null> {
  if (entry.photo === null) return null;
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

/** Every generation, earliest first, with its heading, its people and its count of living people. */
export async function generations(lang: Lang, photoSize: number) {
  const w = words[lang];
  return Promise.all(
    data.generations.map(async (generation, index) => {
      const ordinal = ordinals[lang][index];
      if (ordinal === undefined)
        throw new Error(`family-tree.json: no ordinal word for generation ${index + 1}`);
      const people: Person[] = await Promise.all(
        (generation.people as Entry[]).map(async (entry) => {
          const name = entry[lang];
          const woman = entry.gender === "woman";
          const role =
            entry.role === "child" || entry.role === "partner" ? w.roles[entry.role] : null;
          if (role === null)
            throw new Error(`family-tree.json: ${entry.id} has no role partner or child`);
          return {
            name: name ?? w.nameUnknown,
            initial: initial(name, lang),
            otherName: entry[other(lang)],
            role: role[woman ? 1 : 0],
            years: years(entry, lang),
            gender: woman ? "woman" : "man",
            photo: await photo(entry, w.photoOf(name ?? w.nameUnknown), photoSize),
          };
        }),
      );
      const living = "living" in generation ? Number(generation.living) : 0;
      return { number: index + 1, heading: w.generation(ordinal), people, living };
    }),
  );
}
