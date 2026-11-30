// How a person relates to the creator, for their page (the second addendum of
// docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md). Worked out from the tree's parent links only: the
// nearest common ancestor and how many generations each side is from it. Cousins follow the usual English terms: the
// degree is one less than the shorter side, and "removed" counts the generations between the two. A gender that is
// not recorded takes the neutral word. Partners read by partnership ("<Name>'s partner"), never husband or wife.
// With no blood tie to the creator, the line relates to the creator's partner, whose own family it is; where nothing
// can be worked out, there is no line.
import { creator, type Person, person } from "./model";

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
    if (b === 1) return pick(p, ["son", "daughter", "child"]);
    return greats(b - 2) + pick(p, ["grandson", "granddaughter", "grandchild"]);
  }
  if (a === 1 && b === 1) return pick(p, ["brother", "sister", "sibling"]);
  if (a === 1) {
    if (b === 2) return pick(p, ["nephew", "niece", "sibling's child"]);
    return greats(b - 3) + pick(p, ["grandnephew", "grandniece", "sibling's grandchild"]);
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

/** What `id` is to `to` by blood, or null. */
function blood(id: string, to: string): string | null {
  const mine = ancestry(id);
  const theirs = ancestry(to);
  let best: [number, number] | null = null;
  for (const [ancestor, b] of mine) {
    const a = theirs.get(ancestor);
    if (a !== undefined && (best === null || a + b < best[0] + best[1])) best = [a, b];
  }
  return best ? word(person(id), best[0], best[1]) : null;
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
