// Family mode's tree, read once from the data (docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md).
// Only family pages import this module, through astro.config.mjs's "@tree-page" and the family routes; the public
// data has no ids for the living, so a public build must never reach it.
//
// - Everyone is a person by id. One person may appear twice under one id: a child in their own family and a partner,
//   with "from", in another. Both entries say the same.
// - The creator is one person and never changes: "creator": true. Any "keeper" in the data is ignored; keepers per
//   branch may come later, and the line here is the creator's.
// - The line is worked out from the data: the creator's ancestors, through every family; a family the creator is
//   not in follows its "line" child.
// - Every other member with children gets a branch, nested at most three deep; deeper, a link leads to that
//   person's page.
// - A former partner shows only with their consent, as on the public tree; without it, they are left out entirely.
// - Anyone may have a gender, "man" or "woman"; without one it is "not recorded". Each shows by colour and ring
//   shape, with words for screen readers. No one reads "Husband", "Wife", "Son" or "Daughter": not everyone marries.
// - An entry is born into its family; its partner joined it. A family's child list is complete only where the data
//   says "childrenComplete"; otherwise its children are the known ones.
// - "born" is the official year; "actualBorn", only where the actual year differs. Ages come from the actual year and
//   the build's year, so a yearly build moves them on.

import data from "@tree-data";

interface Entry {
  id?: string;
  en?: string | null;
  ta?: string | null;
  gender?: string;
  born?: number | null;
  actualBorn?: number;
  died?: number | null;
  approx?: boolean;
  living?: boolean;
  line?: boolean;
  creator?: boolean;
  from?: string;
  birthOrder?: boolean;
  childrenComplete?: boolean;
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

export interface Place {
  id: string;
  title: string;
  generation: number;
}

export interface Person {
  id: string;
  name: string | null; // null: unnamed, or a deceased person whose name is not known
  ta: string | null; // their name in Tamil, shown after the English where the record has it; null without a name
  living: boolean;
  creator: boolean;
  unnamed: boolean;
  former: boolean; // a former partner, shown with their consent
  gender: "man" | "woman" | null; // null: not recorded
  years: string; // "Born 1948 · turns 78 this year", "About 1910 to 1980" or "Years not recorded"
  parents: string[];
  partners: string[];
  children: string[];
  from: { id: string; title: string } | null; // the family a partner comes from
  places: Place[]; // each family the person is in, with their generation there
  joined: { partner: string; family: { id: string; title: string } }[]; // each family they joined, and with whom
  lists: boolean[]; // for each couple holding their children: is that child list complete?
}

export interface Member {
  id: string;
  partner: string | null;
  branch: Member[] | null; // their children, in a fold
  more: boolean; // children too deep to nest: a link to their page instead
  complete: boolean; // the data says their child list is complete
  family: FamilyBranch | null; // the partner's own family, when it is not a top-level section
  familyLink: { id: string; title: string } | null; // that family, already opened under an earlier partner
}

/** A family that is not top level, opened under the card of the partner who comes from it. */
export interface FamilyBranch {
  id: string;
  title: string;
  size: number;
  root: { id: string; partner: string | null };
  children: Member[];
}

export interface Generation {
  label: string;
  members: Member[];
  complete: boolean | null; // the parents' child list is complete; null for the first generation
}

export interface Join {
  text: string;
  href: string;
}

export interface FamilyView {
  id: string;
  title: string;
  note: string | null;
  generations: Generation[];
  joins: Join[];
}

export const MAX_DEPTH = 3; // nested branches; a fourth becomes a link to the person's page

/** The year the site is built: ages are worked out from it, so the yearly build moves them on. */
export const THIS_YEAR = new Date().getUTCFullYear();

const tree = data.families as Family[];
export const familyList = tree.map((f) => ({ id: f.id, title: f.title }));
export const people = new Map<string, Person>();

const NOT_RECORDED = "Years not recorded";

/** The years as a card shows them: the actual birth year first, the official one where it differs, and for the
 * living with an exact year, the age they turn this year. */
function years(e: Entry): string {
  const born = e.actualBorn ?? e.born ?? null;
  const official =
    e.actualBorn != null && e.born != null && e.actualBorn !== e.born
      ? `officially ${e.born}`
      : null;
  if (e.living) {
    if (born === null) return NOT_RECORDED;
    // No-break spaces keep "turns N this year" on one line.
    const age = e.approx ? null : `turns\u00a0${THIS_YEAR - born}\u00a0this\u00a0year`;
    return [`${e.approx ? "Born about" : "Born"} ${born}`, official, age]
      .filter(Boolean)
      .join(" · ");
  }
  const known = [born, e.died ?? null].filter((y) => y !== null).map(String);
  const text = known.length === 2 ? `${known[0]} to ${known[1]}` : known[0];
  if (text === undefined) return NOT_RECORDED;
  return [e.approx ? `About ${text}` : text, official ? `born ${official}` : null]
    .filter(Boolean)
    .join(" · ");
}

function add(list: string[], id: string): void {
  if (!list.includes(id)) list.push(id);
}

const shown = (partner: Entry | undefined): Entry | null =>
  partner === undefined || (partner.former && !partner.consent) ? null : partner;

function record(e: Entry, family: Family, generation: number): Person {
  if (e.id === undefined) throw new Error(`family-tree.json: everyone in ${family.id} needs an id`);
  let p = people.get(e.id);
  if (p === undefined) {
    p = {
      id: e.id,
      name: e.unnamed ? null : (e.en ?? null),
      ta: e.unnamed || !e.en ? null : (e.ta ?? null),
      living: e.living === true,
      creator: e.creator === true,
      unnamed: e.unnamed === true,
      former: e.former === true,
      gender: e.gender === "man" || e.gender === "woman" ? e.gender : null,
      years: years(e),
      parents: [],
      partners: [],
      children: [],
      from: null,
      places: [],
      joined: [],
      lists: [],
    };
    people.set(e.id, p);
  }
  if (e.creator) p.creator = true;
  if (p.gender === null && (e.gender === "man" || e.gender === "woman")) p.gender = e.gender;
  if (e.from) {
    const source = tree.find((f) => f.id === e.from);
    if (source === undefined)
      throw new Error(`family-tree.json: ${e.id} comes from "${e.from}", no such family`);
    p.from = { id: source.id, title: source.title };
  }
  if (!p.places.some((x) => x.id === family.id))
    p.places.push({ id: family.id, title: family.title, generation });
  return p;
}

function walk(e: Entry, family: Family, generation: number, parents: string[]): void {
  const p = record(e, family, generation);
  for (const id of parents) add(p.parents, id);
  const partnerEntry = shown(e.partner);
  const partner = partnerEntry ? record(partnerEntry, family, generation) : null;
  if (partner) {
    add(p.partners, partner.id);
    add(partner.partners, p.id);
    if (!partner.joined.some((j) => j.partner === p.id))
      partner.joined.push({ partner: p.id, family: { id: family.id, title: family.title } });
  }
  if (e.children?.length || e.childrenComplete)
    for (const q of partner ? [p, partner] : [p]) q.lists.push(e.childrenComplete === true);
  const couple = partner ? [p.id, partner.id] : [p.id];
  for (const child of e.children ?? []) {
    walk(child, family, generation + 1, couple);
    const id = child.id as string;
    add(p.children, id);
    if (partner) add(partner.children, id);
  }
}

for (const family of tree) if (family.root) walk(family.root, family, 1, []);

// The creator: the one person marked "creator".
function findCreator(): Person | null {
  const marked = [...people.values()].filter((p) => p.creator);
  if (marked.length > 1) throw new Error("family-tree.json: more than one creator");
  return marked[0] ?? null;
}

function entries(e: Entry): Entry[] {
  const partner = shown(e.partner);
  return [e, ...(partner ? [partner] : []), ...(e.children ?? []).flatMap(entries)];
}

export const creator = findCreator();

export const person = (id: string): Person => {
  const p = people.get(id);
  if (p === undefined) throw new Error(`family mode: no person ${id}`);
  return p;
};

const ancestors = new Set<string>();
function climb(id: string): void {
  for (const parent of person(id).parents) {
    if (!ancestors.has(parent)) {
      ancestors.add(parent);
      climb(parent);
    }
  }
}
if (creator) climb(creator.id);

/** On the creator's line: one of the creator's ancestors. */
export const onLine = (id: string): boolean => ancestors.has(id);

/** Everyone who may sign in and see the tree from their own place: the living, the unnamed included. Each part of a
 * page that depends on the viewer is marked data-for-viewer="<id>" and hidden, one for each of them
 * (docs/decisions/2026-12-02-every-relative-sees-the-tree-from-their-own-place.md). */
export const viewers = [...people.values()].filter((p) => p.living).map((p) => p.id);

/** Where a viewer is: the family they were born into, else the first they joined. */
export function viewerPlace(id: string): { title: string; generation: number; joined: boolean } {
  const p = person(id);
  const born = p.places.find((x) => !p.joined.some((j) => j.family.id === x.id));
  const place = born ?? (p.places[0] as Place);
  return { title: place.title, generation: place.generation, joined: born === undefined };
}

/** The words for an unnamed person, by relationship: never husband or wife (the owner's decision). */
export type Gender = "man" | "woman" | "none";
export const genderOf = (p: Person): Gender => p.gender ?? "none";
export const genderWords: Record<Gender, string> = {
  man: "man",
  woman: "woman",
  none: "gender not recorded",
};

// The avatar's look: the creator's gold; the deceased's tinted fill; the living's sand with a ring in their colour; a
// dashed ring for someone whose gender is not recorded.
export type Tone = "creator" | "man" | "woman" | "living-man" | "living-woman" | "unrecorded";
export function tone(p: Person): Tone {
  if (p.creator) return "creator";
  if (p.gender === null) return "unrecorded";
  return p.living ? `living-${p.gender}` : p.gender;
}

export function label(p: Person): string {
  if (p.name) return p.name;
  const partner = p.partners.map(person).find((q) => q.name);
  if (partner) return `${partner.name}'s partner`;
  if (!p.unnamed) return "Name unknown";
  const parents = p.parents.map(person).filter((q) => q.name);
  if (parents.length) return `Child of ${parents.map((q) => q.name).join(" and ")}`;
  return "Not named here";
}

export function initial(p: Person): string {
  if (!p.name) return "";
  const first = new Intl.Segmenter("en", { granularity: "grapheme" })
    .segment(p.name)
    [Symbol.iterator]()
    .next();
  return first.done ? "" : first.value.segment;
}

export function siblings(p: Person): string[] {
  const out: string[] = [];
  for (const parent of p.parents)
    for (const c of person(parent).children) if (c !== p.id) add(out, c);
  return out;
}

export function grandchildren(p: Person): number {
  return new Set(p.children.flatMap((c) => person(c).children)).size;
}

export function descendants(id: string): number {
  const seen = new Set<string>();
  const down = (x: string): void => {
    for (const c of person(x).children) {
      if (!seen.has(c)) {
        seen.add(c);
        down(c);
      }
    }
  };
  down(id);
  return seen.size;
}

export const count = (n: number, one: string, many: string): string =>
  `${n} ${n === 1 ? one : many}`;

/** Whether a person's children are all recorded: every couple holding them says its list is complete. GEDCOM 7 keeps
 * "none" apart from "unknown" the same way; without the mark, the children shown are the known ones. */
export const childrenComplete = (p: Person): boolean =>
  p.lists.length > 0 && p.lists.every(Boolean);

/** "2 children" for a complete list, else "2 known children". */
export const childCount = (n: number, complete: boolean): string =>
  complete ? count(n, "child", "children") : count(n, "known child", "known children");

/** A couple as [born into the family, joined it]: the one who joined is the data's partner. */
export function bornIn(a: string, b: string): [string, string] {
  return person(a).joined.some((j) => j.partner === b) ? [b, a] : [a, b];
}

/** A family's members by generation for Everyone: each born into it, with the partners who joined them. */
export function roster(familyId: string): [number, { id: string; joined: string[] }[]][] {
  const f = tree.find((x) => x.id === familyId);
  const out = new Map<number, { id: string; joined: string[] }[]>();
  const visit = (e: Entry, generation: number): void => {
    const partner = shown(e.partner);
    const list = out.get(generation) ?? [];
    list.push({ id: e.id as string, joined: partner?.id ? [partner.id] : [] });
    out.set(generation, list);
    for (const c of e.children ?? []) visit(c, generation + 1);
  };
  if (f?.root) visit(f.root, 1);
  return [...out.entries()].sort((x, y) => x[0] - y[0]);
}

/** Who is in each family, by id. */
const membersOf = (f: Family): Set<string> =>
  new Set((f.root ? entries(f.root) : []).map((e) => e.id as string));

/** A family is top level when it holds the creator or one of the creator's ancestors; so is one that no partner comes
 * from, so that no family is ever lost. Any other family opens under the card of a partner who comes from it. */
const named = new Set(
  tree.flatMap((f) => (f.root ? entries(f.root) : [])).flatMap((e) => (e.from ? [e.from] : [])),
);
export const topLevel = tree.filter(
  (f) => [...membersOf(f)].some((id) => onLine(id) || id === creator?.id) || !named.has(f.id),
);
const isTop = (id: string): boolean => topLevel.some((f) => f.id === id);

/** The tree page's state while it is built: which family branches are placed, and which are being built. */
interface Build {
  placed: Set<string>;
  building: Set<string>;
}

function familyBranch(id: string, depth: number, build: Build): FamilyBranch | null {
  const f = tree.find((x) => x.id === id);
  if (f?.root?.id === undefined || build.building.has(id)) return null;
  build.placed.add(id);
  build.building.add(id);
  const root = f.root;
  const children = (root.children ?? []).map((k) => member(k, false, depth + 1, build));
  build.building.delete(id);
  return {
    id,
    title: f.title,
    size: membersOf(f).size,
    root: { id: root.id as string, partner: shown(root.partner)?.id ?? null },
    children,
  };
}

function member(e: Entry, followed: boolean, depth: number, build: Build): Member {
  const partner = shown(e.partner);
  const from = partner?.from && !isTop(partner.from) ? partner.from : null;
  const first = from !== null && !build.placed.has(from);
  const source = from ? tree.find((f) => f.id === from) : undefined;
  // The family first: on the page it sits under the partner's card, above the member's own children.
  const family = first && from ? familyBranch(from, depth + 1, build) : null;
  const kids = followed ? [] : (e.children ?? []);
  const nest = kids.length > 0 && depth < MAX_DEPTH;
  return {
    id: e.id as string,
    partner: partner?.id ?? null,
    branch: nest ? kids.map((k) => member(k, false, depth + 1, build)) : null,
    more: kids.length > 0 && !nest,
    complete: e.childrenComplete === true,
    family,
    familyLink: !first && source ? { id: source.id, title: source.title } : null,
  };
}

/** Where a family is on the tree: its section, or its branch on the page with every branch open. */
export function familyHref(familyId: string): string {
  return isTop(familyId) ? `/family-tree#${familyId}` : `/family-tree/all#family-${familyId}`;
}

/** Where a family's root is, for a "from <family>" badge: the family on the tree page, or its root's own page. */
export function fromHref(familyId: string, context: "tree" | "person"): string {
  const root = tree.find((f) => f.id === familyId)?.root?.id;
  if (context === "tree" && isTop(familyId)) return `/family-tree#${familyId}`;
  return root ? `/people/${root}` : `/family-tree#${familyId}`;
}

function generations(root: Entry, build: Build): Generation[] {
  const out: Generation[] = [];
  let level: Entry[] = [root];
  let parent: Entry | null = null;
  for (let number = 1; level.length > 0; number++) {
    const next =
      level.find(
        (c) =>
          c.id !== undefined && (onLine(c.id) || people.get(c.id)?.creator) && c.children?.length,
      ) ??
      level.find((c) => c.line && c.children?.length) ??
      (level.length === 1 && level[0]?.children?.length ? level[0] : undefined);
    const words = parent?.birthOrder ? "their children, oldest first" : "their children";
    out.push({
      label: number === 1 ? "Generation 1" : `Generation ${number} · ${words}`,
      members: level.map((e) => member(e, e === next, 0, build)),
      complete: parent === null ? null : parent.childrenComplete === true,
    });
    if (next === undefined) break;
    parent = next;
    level = next.children ?? [];
  }
  return out;
}

/** Where a person is on the tree page as it opens, and in which branch, if any. */
function locate(views: FamilyView[], id: string): { anchor: string; closed: boolean } | null {
  const find = (list: Member[], closed: boolean): { anchor: string; closed: boolean } | null => {
    for (const m of list) {
      if (m.id === id || m.partner === id) return { anchor: `person-${m.id}`, closed };
      const f = m.family;
      if (f && (f.root.id === id || f.root.partner === id))
        return { anchor: `person-${f.root.id}`, closed: true };
      const inner = (f ? find(f.children, true) : null) ?? (m.branch ? find(m.branch, true) : null);
      if (inner) return inner;
    }
    return null;
  };
  for (const f of views)
    for (const g of f.generations) {
      const hit = find(g.members, false);
      if (hit) return hit;
    }
  return null;
}

export function families(): FamilyView[] {
  const build: Build = { placed: new Set(), building: new Set() };
  const views: FamilyView[] = topLevel.map((f) => ({
    id: f.id,
    title: f.title,
    note: f.note ?? null,
    generations: f.root ? generations(f.root, build) : [],
    joins: [],
  }));
  // Every couple whose partner comes from another family is a join of that family, in the data's order.
  for (const host of tree) {
    for (const e of host.root ? entries(host.root) : []) {
      const partner = shown(e.partner);
      if (!partner?.from || e.id === undefined) continue;
      const view = views.find((v) => v.id === partner.from);
      const at = locate(views, e.id);
      if (view === undefined || at === null) continue;
      const names = [label(person(e.id)), label(person(partner.id as string))].join(" and ");
      view.joins.push({
        text: `Joins ${host.title} at ${names}`,
        href: `${at.closed ? "/family-tree/all" : ""}#${at.anchor}`,
      });
    }
  }
  return views;
}

/** The anchor of a person on /family-tree/all, where every branch is open. */
export function treeAnchor(id: string): string | null {
  return locate(families(), id)?.anchor ?? null;
}
