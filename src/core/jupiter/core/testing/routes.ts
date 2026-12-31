// Checks on an app's route table (`routes.ts`), for its test (ADR 0027).
import { existsSync } from "node:fs";
import { relative, sep } from "node:path";

import type { RouteConfigEntry } from "@react-router/dev/routes";
import { expect } from "vitest";

export interface RouteRow {
  /** The route id. */
  id: string;
  /** The URL of the route, from where the table is mounted. */
  path: string;
  /** The route module. */
  file: string;
}

/** Every route of a table, nested ones included, with its whole path. */
export function routeRows(
  routes: RouteConfigEntry[],
  parentPath: string = "",
): RouteRow[] {
  return routes.flatMap((route) => {
    const path = [parentPath, route.path ?? ""].filter(Boolean).join("/");
    return [
      { id: route.id ?? "", path, file: route.file },
      ...routeRows(route.children ?? [], path),
    ];
  });
}

/**
 * Checks that every module a table names is there, under `routesDir`, and
 * that each route's id is `apps/` and its module's path, so ids are unique
 * and say where the module is. No two routes may answer the same URL.
 */
export function expectSoundRoutes(
  routes: RouteConfigEntry[],
  routesDir: string,
): RouteRow[] {
  const rows = routeRows(routes);
  for (const row of rows) {
    expect(existsSync(row.file), row.file).toBe(true);
    const module = relative(routesDir, row.file);
    expect(module.startsWith(".."), row.file).toBe(false);
    const expectedId = `apps/${module
      .replace(/\.tsx?$/u, "")
      .split(sep)
      .join("/")}`;
    expect(row.id, row.file).toBe(expectedId);
  }
  const paths = rows.filter((row) => row.path !== "").map((row) => row.path);
  expect(new Set(paths).size, paths.join(", ")).toBe(paths.length);
  return rows;
}
