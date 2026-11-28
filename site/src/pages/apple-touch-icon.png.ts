import { iconPng } from "../lib/icons";

export async function GET(): Promise<Response> {
  return new Response(await iconPng(180));
}
