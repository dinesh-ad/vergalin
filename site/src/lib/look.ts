// For the two pages both sites build from one file, privacy.astro and 404.astro: their words stand once, and only the
// family site's look needs classes in them. The public site's rules for them are in src/river/river.css (.quiet).
import { SITE_MODE } from "astro:env/server";

export const family = SITE_MODE === "family";

/** The family look's classes in a family build, and none in a public one. */
export const own = (classes: string): string | undefined => (family ? classes : undefined);
