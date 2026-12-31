import { icon } from "../river/icons";

export function GET(): Response {
  return new Response(icon);
}
