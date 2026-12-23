// @vitest-environment node
import { readFileSync, readdirSync } from "node:fs";
import { join, relative, resolve } from "node:path";

import { routeRows } from "@jupiter/core/testing/routes";
import { describe, expect, it } from "vitest";

import routes from "~/routes";

const REPO = resolve(import.meta.dirname, "../../..");
const SOURCES = ["src/webui/app", "src/core/jupiter/core"];

/** The segments of every page the WebUI serves, a param as `null`. */
const PAGES: Array<Array<string | null>> = routeRows(routes).map((row) =>
  row.path
    .split("/")
    .filter(Boolean)
    .map((segment) => (segment.startsWith(":") ? null : segment)),
);

function sourceFiles(dir: string): string[] {
  return readdirSync(join(REPO, dir), { recursive: true, encoding: "utf8" })
    .filter(
      (file) =>
        /\.tsx?$/u.test(file) &&
        !/\.test\.tsx?$/u.test(file) &&
        !file.split("/").includes("testing"),
    )
    .map((file) => join(dir, file));
}

/**
 * A path the code writes out, as segments, an interpolated one as `null`, and
 * whether it is only the start of one (it goes on in code, or is a base path
 * other paths are built on).
 */
interface WrittenPath {
  segments: Array<string | null>;
  prefix: boolean;
}

function parse(literal: string, closed: boolean, isBase: boolean): WrittenPath {
  let prefix = !closed || isBase || literal.endsWith("/");
  const segments: Array<string | null> = [];
  for (const segment of literal.split("/").filter(Boolean)) {
    if (/^\$\{[^}]*\}$/u.test(segment)) {
      segments.push(null);
    } else if (segment.includes("${")) {
      // Built on further in code, as with `chores${url.search}`.
      const start = segment.slice(0, segment.indexOf("${"));
      if (start !== "") {
        segments.push(start);
      }
      prefix = true;
      break;
    } else {
      segments.push(segment);
    }
  }
  return { segments, prefix };
}

function served(path: WrittenPath): boolean {
  return PAGES.some(
    (page) =>
      (path.prefix
        ? page.length >= path.segments.length
        : page.length === path.segments.length) &&
      path.segments.every(
        (segment, index) =>
          segment === null || page[index] === null || page[index] === segment,
      ),
  );
}

/** Every `/app/...` path written in the code, with where it is. */
function writtenPaths(): Array<{
  where: string;
  literal: string;
  path: WrittenPath;
}> {
  const found = [];
  const literal =
    /(const [A-Z_]+ = )?[`"'](\/app\/(?:[^`"'\s?#$]|\$\{[^}]*\})*)(.)/gu;
  for (const file of SOURCES.flatMap(sourceFiles)) {
    const source = readFileSync(join(REPO, file), "utf8");
    for (const match of source.matchAll(literal)) {
      const closed = ["`", '"', "'", "?", "#"].includes(match[3]);
      const line = source.slice(0, match.index).split("\n").length;
      found.push({
        where: `${relative(REPO, join(REPO, file))}:${line}`,
        literal: match[2],
        path: parse(match[2], closed, match[1] !== undefined),
      });
    }
  }
  return found;
}

describe("the routes of the WebUI", () => {
  it("serve every page the code links, posts or redirects to", () => {
    const written = writtenPaths();

    expect(written.length).toBeGreaterThan(500);
    expect(
      written
        .filter(({ path }) => !served(path))
        .map(({ where, literal }) => `${where} ${literal}`),
    ).toEqual([]);
  });

  it("would catch a path to a page that is not there", () => {
    expect(served(parse("/app/workspace/account/api-key", true, false))).toBe(
      false,
    );
    expect(
      served(parse("/app/workspace/account/api-key/${id}", true, false)),
    ).toBe(true);
    expect(
      served(
        parse("/app/workspace/apps/chores/chores${url.search}", true, false),
      ),
    ).toBe(true);
    expect(served(parse("/app/public/schedule/export", true, true))).toBe(true);
  });
});
