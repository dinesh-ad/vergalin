import { ico } from "../lib/icons";
import { iconPng } from "../river/icons";

export async function GET(): Promise<Response> {
  return new Response(ico(await iconPng(32), 32));
}
