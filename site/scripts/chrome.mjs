// Where the browser checks (accessibility.mjs, menu.mjs) find Chrome.
import { statSync } from "node:fs";
import { delimiter, join } from "node:path";

/** CHROME, or the named program found on PATH. */
export function chromePath() {
  const name = process.env.CHROME ?? "google-chrome";
  if (name.includes("/")) return name;
  for (const dir of (process.env.PATH ?? "").split(delimiter)) {
    try {
      if (statSync(join(dir, name)).isFile()) return join(dir, name);
    } catch {
      // not in this folder
    }
  }
  return name;
}
