import { iconPng } from "@icons";
import { ico } from "../lib/icons";

export async function GET(): Promise<Response> {
  return new Response(ico(await iconPng(32), 32));
}
