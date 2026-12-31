import { icon } from "@icons";

export function GET(): Response {
  return new Response(icon);
}
