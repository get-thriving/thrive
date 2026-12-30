import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

/**
 * A Vite plugin that has the dev server notice a new WebAPI client.
 *
 * Vite bundles the client once and keeps it, and so does the browser, for as long
 * as the lockfile and the config stay the same. A client that was generated or
 * compiled again changes neither, so the page went on with the one before, without
 * the enums and services that are new. The names of the plugins are part of the
 * config, so one named after what is in the client changes it when the client does.
 */
export function freshWebapiClient(distDir: string): {
  name: string;
  apply: "serve";
} {
  return {
    name: `fresh-webapi-client:${hashOfScripts(distDir)}`,
    apply: "serve",
  };
}

function hashOfScripts(dir: string): string {
  // A build may come before the client is compiled, and has no use for this.
  if (!existsSync(dir)) {
    return "not-compiled";
  }
  const hash = createHash("sha256");
  const scripts = readdirSync(dir, { recursive: true, encoding: "utf8" })
    .filter((file) => file.endsWith(".js"))
    .sort();
  for (const script of scripts) {
    hash.update(script).update(readFileSync(join(dir, script)));
  }
  return hash.digest("hex").slice(0, 16);
}
