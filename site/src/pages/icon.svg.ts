import { icon } from "../lib/icons";

export function GET(): Response {
  return new Response(icon);
}
