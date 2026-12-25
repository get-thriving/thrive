// @vitest-environment node
import { readdirSync } from "node:fs";
import { join, resolve } from "node:path";

import { routeRows } from "@jupiter/core/testing/routes";
import { describe, expect, it } from "vitest";

import routes from "~/routes";

const APP = resolve(import.meta.dirname);

describe("the routes of the landing page", () => {
  const rows = routeRows(routes);

  it("name a module for every route, and every module is a route", () => {
    const modules = readdirSync(join(APP, "routes"))
      .filter((file) => /\.tsx$/u.test(file) && !/\.test\./u.test(file))
      .map((file) => `routes/${file}`)
      .sort();

    expect(rows.map((row) => row.file).sort()).toEqual(modules);
  });

  it("are each rendered to a page at build time, as there is no server", async () => {
    // Outside the app, so not under an alias: by its path.
    const { default: config } = await import(
      join(APP, "..", "react-router.config.ts")
    );
    const pages = rows
      .filter((row) => row.file !== "routes/site.tsx")
      .map((row) => `/${row.path}`);

    expect([...(config.prerender as string[])].sort()).toEqual(pages.sort());
    expect(config.ssr).toBe(false);
  });
});
