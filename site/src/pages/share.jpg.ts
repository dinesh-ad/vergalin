import { shareJpeg } from "../river/share";

export async function GET(): Promise<Response> {
  return new Response(await shareJpeg());
}
