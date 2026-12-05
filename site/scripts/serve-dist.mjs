// Serve a built site on a local port, as the host does: page.html at /page, index.html at /, and 404.html with status
// 404 for anything else. Every response carries the "/*" headers of the folder's _headers, so a page loads under the
// same Content-Security-Policy as the live site. readme-images.mjs and accessibility.mjs share it.
import { existsSync, readFileSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, normalize, resolve, sep } from "node:path";

const types = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css",
  ".svg": "image/svg+xml",
  ".woff2": "font/woff2",
  ".png": "image/png",
  ".ico": "image/x-icon",
  ".jpg": "image/jpeg",
  ".webp": "image/webp",
};

/** The headers of the "/*" block of a _headers file: indented "Name: value" lines under the path "/*". */
export function everyPathHeaders(text) {
  const found = {};
  let inBlock = false;
  for (const line of text.split("\n")) {
    if (!line.trim() || line.startsWith("#")) continue;
    if (!/^\s/.test(line)) {
      inBlock = line.trim() === "/*";
      continue;
    }
    const header = /^\s+([^:\s]+):\s*(.*\S)/.exec(line);
    if (inBlock && header) found[header[1]] = header[2];
  }
  return found;
}

/** Start serving dist on a free port of localhost; resolves to { server, origin }. */
export async function serve(folder) {
  const dist = resolve(folder);
  const headersFile = join(dist, "_headers");
  const every = existsSync(headersFile) ? everyPathHeaders(readFileSync(headersFile, "utf8")) : {};
  const file = (name) => {
    const path = normalize(join(dist, name));
    if (!path.startsWith(dist + sep)) return null;
    try {
      return statSync(path).isFile() ? path : null;
    } catch {
      return null;
    }
  };
  const server = createServer((request, response) => {
    const path = decodeURIComponent(new URL(request.url ?? "/", "http://localhost").pathname);
    const candidates = path === "/" ? ["index.html"] : [path.slice(1), `${path.slice(1)}.html`];
    let found = candidates.map(file).find(Boolean) ?? null;
    let status = 200;
    if (found === null) {
      found = file("404.html");
      status = 404;
    }
    if (found === null) {
      response.writeHead(404, every).end();
      return;
    }
    response.writeHead(status, {
      ...every,
      "content-type": types[extname(found)] ?? "application/octet-stream",
    });
    response.end(readFileSync(found));
  });
  await new Promise((resolve) => server.listen(0, "localhost", resolve));
  return { server, origin: `http://localhost:${server.address().port}` };
}
