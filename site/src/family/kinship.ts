// How a person relates to the creator, for their page (the second addendum of
// docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md), and to each viewer
// (docs/decisions/2026-12-02-every-relative-sees-the-tree-from-their-own-place.md). Worked out from the tree's parent links only: the
// nearest common ancestor and how many generations each side is from it. Cousins follow the usual English terms: the
// degree is one less than the shorter side, and "removed" counts the generations between the two. A gender that is
// not recorded takes the neutral word. Partners read by partnership ("<Name>'s partner"), never husband or wife.
// With no blood tie to the creator, the line relates to the creator's partner, whose own family it is; where nothing
// can be worked out, there is no line.
import { creator, type Person, type Place, people, person } from "./model";

type Words = [man: string, woman: string, neutral: string];

const greats = (n: number): string => "great-".repeat(Math.max(0, n));

function pick(p: Person, words: Words): string {
  return p.gender === "man" ? words[0] : p.gender === "woman" ? words[1] : words[2];
}

/** Every ancestor of a person, with how many generations up it is; the person is 0. */
function ancestry(id: string): Map<string, number> {
  const out = new Map<string, number>([[id, 0]]);
  const queue = [id];
  while (queue.length > 0) {
    const at = queue.shift() as string;
    const depth = out.get(at) as number;
    for (const parent of person(at).parents) {
      if (!out.has(parent)) {
        out.set(parent, depth + 1);
        queue.push(parent);
      }
    }
  }
  return out;
}

const ordinal = [
  "",
  "",
  "second",
  "third",
  "fourth",
  "fifth",
  "sixth",
  "seventh",
  "eighth",
  "ninth",
];
const times = ["", "once", "twice", "three times", "four times", "five times"];

/** The word for what `p` is to someone a generations below the common ancestor, p being b generations below it. */
function word(p: Person, a: number, b: number): string | null {
  if (a === 0 && b === 0) return null;
  if (b === 0) {
    if (a === 1) return pick(p, ["father", "mother", "parent"]);
    return greats(a - 2) + pick(p, ["grandfather", "grandmother", "grandparent"]);
  }
  if (a === 0) {
    if (b === 1) return "child";
    return `${greats(b - 2)}grandchild`;
  }
  if (a === 1 && b === 1) return pick(p, ["brother", "sister", "sibling"]);
  if (a === 1) {
    if (b === 2) return pick(p, ["nephew", "niece", "sibling's child"]);
    return pick(p, [
      `${greats(b - 3)}grandnephew`,
      `${greats(b - 3)}grandniece`,
      `sibling's ${greats(b - 3)}grandchild`,
    ]);
  }
  if (b === 1) {
    if (a === 2) return pick(p, ["uncle", "aunt", "parent's sibling"]);
    return greats(a - 3) + pick(p, ["great-uncle", "great-aunt", "grandparent's sibling"]);
  }
  const degree = Math.min(a, b) - 1;
  const removed = Math.abs(a - b);
  const name = degree === 1 ? "cousin" : `${ordinal[degree] ?? `${degree}th`} cousin`;
  return removed === 0 ? name : `${name} ${times[removed] ?? `${removed} times`} removed`;
}

/** A tie by blood: the nearest common ancestor, and how many generations each of the two is below them. */
interface Tie {
  top: string;
  a: number;
  b: number;
}

function nearest(to: string, id: string): Tie | null {
  const mine = ancestry(id);
  const theirs = ancestry(to);
  let best: Tie | null = null;
  for (const [top, b] of mine) {
    const a = theirs.get(top);
    if (a !== undefined && (best === null || a + b < best.a + best.b)) best = { top, a, b };
  }
  return best;
}

/** What `id` is to `to` by blood, or null. */
function blood(id: string, to: string): string | null {
  const tie = nearest(to, id);
  return tie ? word(person(id), tie.a, tie.b) : null;
}

/** "<Name>'s <relation>", "<Name>'s <relation>'s partner", or null when nothing can be worked out. */
export function relation(id: string): string | null {
  if (creator === null || id === creator.id) return null;
  const anchors = [creator, ...creator.partners.map(person).filter((q) => q.name)];
  for (const anchor of anchors) {
    if (id === anchor.id) continue;
    if (anchor === creator && creator.partners.includes(id)) return `${creator.name}'s partner`;
    const direct = blood(id, anchor.id);
    if (direct) return `${anchor.name}'s ${direct}`;
  }
  for (const anchor of anchors)
    for (const partner of person(id).partners) {
      if (partner === anchor.id) continue;
      const via = blood(partner, anchor.id);
      if (via) return `${anchor.name}'s ${via}'s partner`;
    }
  return null;
}

// From any person to any other, for the viewer's own view. A route is a chain of steps, by blood or to a partner, and
// reads as words joined by "'s": "Your cousin's partner's mother". Never "in-law": not everyone marries. A longer one
// is hard to follow, so it reads "Family by partnership, through <family>", or "in your family" for the viewer's own.

type Step = { to: string; partner: true } | ({ to: string; partner: false } & Tie);

/** The most possessive steps a line may have: "uncle's partner's niece" is three. With no two partner links running,
 * that is at most two of them. */
const MOST_STEPS = 3;

/** The routes from a person to everyone within reach, worked out once each. */
const searched = new Map<string, Map<string, Step[]>>();

/** The shortest route to each person: the fewest partner links, then steps, then generations. Two steps by blood never
 * follow each other (one step covers the whole tie), nor do two partner links. */
function search(from: string): Map<string, Step[]> {
  const known = searched.get(from);
  if (known) return known;
  const best = new Map<string, Step[]>();
  const done = new Set<string>();
  const queue: { at: string; route: Step[]; cost: number }[] = [{ at: from, route: [], cost: 0 }];
  while (queue.length > 0) {
    queue.sort((x, y) => x.cost - y.cost);
    const { at, route, cost } = queue.shift() as (typeof queue)[number];
    const last = route.at(-1);
    const state = `${at} ${last === undefined ? "start" : last.partner ? "partner" : "blood"}`;
    if (done.has(state)) continue;
    done.add(state);
    if (!best.has(at)) best.set(at, route);
    if (last === undefined || !last.partner)
      for (const to of person(at).partners)
        queue.push({ at: to, route: [...route, { to, partner: true }], cost: cost + 1_001_000 });
    if (last === undefined || last.partner)
      for (const to of people.keys()) {
        const tie = to === at ? null : nearest(at, to);
        if (tie === null) continue;
        const step = { to, partner: false as const, ...tie };
        queue.push({ at: to, route: [...route, step], cost: cost + 1000 + tie.a + tie.b });
      }
  }
  searched.set(from, best);
  return best;
}

/** The route from one person to another. Found from whichever id sorts first and turned round for the other, so the
 * two views are always each other's inverse. */
function route(from: string, to: string): Step[] | null {
  if (from < to) return search(from).get(to) ?? null;
  const back = search(to).get(from);
  if (back === undefined) return null;
  const stops = [to, ...back.map((s) => s.to)];
  return back
    .map((s, i): Step => {
      const target = stops[i] as string;
      return s.partner
        ? { to: target, partner: true }
        : { to: target, partner: false, top: s.top, a: s.b, b: s.a };
    })
    .reverse();
}

/** A route in words, "partner's brother"; null when it has more possessive steps than a line may have. */
function inWords(steps: Step[]): string | null {
  const words = steps
    .map((s) => (s.partner ? "partner" : word(person(s.to), s.a, s.b)))
    .join("'s ");
  return words.split("'s ").length <= MOST_STEPS ? words : null;
}

/** The family a route goes through: of those the person at its end belongs to, the nearest to its start. */
function through(viewer: string, steps: Step[], id: string): Place | null {
  const theirs = person(id).places;
  for (const stop of [viewer, ...steps.map((s) => s.to)])
    for (const place of person(stop).places)
      if (theirs.some((t) => t.id === place.id)) return place;
  return null;
}

/** What a person is to a viewer: "This is you", "Your father", "Your partner's brother", or past three
 * possessive steps "Family by partnership, through <family>" or "in your family"; null when nothing joins them. */
export function relationTo(viewer: string, id: string): string | null {
  if (viewer === id) return "This is you";
  const steps = route(viewer, id);
  if (steps === null) return null;
  const words = inWords(steps);
  if (words) return `Your ${words}`;
  const family = through(viewer, steps, id);
  if (family === null) return null;
  const own = person(viewer).places.some((x) => x.id === family.id);
  return `Family by partnership, ${own ? "in your family" : `through ${family.title}`}`;
}

/** One person on the way from a viewer to someone else, and what they are to the person before them. */
export interface Stop {
  id: string;
  words: string; // "your mother", "her brother", "his partner"
}

/** The links of one step: a partner, or the people a tie by blood passes, up to a parent, across to that parent's
 * brother or sister, then down. */
function links(from: string, step: Step): { id: string; what: string | null }[] {
  if (step.partner) return [{ id: step.to, what: "partner" }];
  // Each side, from the person up to the ancestor they share.
  const climb = (start: string, height: number): string[] => {
    const out = [start];
    for (let left = height; left > 0; left--)
      out.push(
        person(out.at(-1) as string).parents.find(
          (p) => ancestry(p).get(step.top) === left - 1,
        ) as string,
      );
    return out;
  };
  const mine = climb(from, step.a);
  const theirs = climb(step.to, step.b).reverse();
  // Not over the shared parent: from one child of theirs to the other, "her brother".
  const across = step.a > 0 && step.b > 0;
  const link = (a: number, b: number) => (id: string) => ({ id, what: word(person(id), a, b) });
  return [
    ...mine.slice(1, across ? -1 : undefined).map(link(1, 0)),
    ...(across ? theirs.slice(1, 2).map(link(1, 1)) : []),
    ...theirs.slice(across ? 2 : 1).map(link(0, 1)),
  ];
}

const whose = (p: Person): string => pick(p, ["his", "her", "their"]);

/** The people between a viewer and someone else, along the very route that relationTo puts into words, so the two never
 * disagree; null for someone one link away, and where that line names no steps. */
export function path(viewer: string, id: string): Stop[] | null {
  const steps = route(viewer, id);
  if (steps === null || inWords(steps) === null) return null;
  const out: Stop[] = [];
  let at = viewer;
  for (const step of steps) {
    for (const { id: next, what } of links(at, step)) {
      const before = out.at(-1);
      out.push({ id: next, words: `${before ? whose(person(before.id)) : "your"} ${what}` });
    }
    at = step.to;
  }
  return out.length > 1 ? out : null;
}
