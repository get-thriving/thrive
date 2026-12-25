// @vitest-environment node
import { readdirSync } from "node:fs";
import { join, resolve } from "node:path";

import { routeRows } from "@jupiter/core/testing/routes";
import { describe, expect, it } from "vitest";

import routes from "~/routes";

const APP = resolve(import.meta.dirname);

describe("the routes of the published site", () => {
  const rows = routeRows(routes);

  it("name a module for every route, and every module is a route", () => {
    const modules = readdirSync(join(APP, "routes"), {
      recursive: true,
      encoding: "utf8",
    })
      .filter((file) => /\.tsx$/u.test(file) && !/\.test\./u.test(file))
      .map((file) => `routes/${file}`)
      .sort();

    expect(rows.map((row) => row.file).sort()).toEqual(modules);
  });

  it("answer each URL with one route", () => {
    const paths = rows.filter((row) => row.path !== "").map((row) => row.path);

    expect(new Set(paths).size).toBe(paths.length);
  });

  it("put every published page in the shell, but the health check and the page that mends pages", () => {
    const [shell, ...outside] = routes;

    expect(shell.file).toBe("routes/publish.tsx");
    expect(shell.path).toBeUndefined();
    expect(outside.map((route) => route.path)).toEqual([
      "healthz",
      "render-fix",
    ]);
  });

  it("try the catch-all for a link last", () => {
    const children = routes[0].children ?? [];

    expect(children[children.length - 1].path).toBe(":externalId");
  });
});
