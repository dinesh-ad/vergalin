import { touchIconPng } from "../river/icons";

// 180 by 180, with the logo 140 pixels tall: a 20-pixel margin of the dark green all round.
export async function GET(): Promise<Response> {
  return new Response(await touchIconPng(180, 140));
}
