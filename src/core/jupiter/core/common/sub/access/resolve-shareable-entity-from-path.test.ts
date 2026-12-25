import { NamedEntityTag } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { resolveShareableEntityFromPath } from "#/core/common/sub/access/resolve-shareable-entity-from-path";
import { workspacePathForEntityTag } from "#/core/common/workspace-entity-path";

function resolve(path: string, params: Record<string, string> = {}) {
  return resolveShareableEntityFromPath(path, params);
}

describe("resolveShareableEntityFromPath", () => {
  it("finds the entity of every shareable page an app links to", () => {
    const cases: [NamedEntityTag, Record<string, string>][] = [
      [NamedEntityTag.TODO_TASK, { id: "7" }],
      [NamedEntityTag.TIME_PLAN, { id: "7" }],
      [NamedEntityTag.SCHEDULE_STREAM, { id: "7" }],
      [NamedEntityTag.SCHEDULE_EVENT_IN_DAY, { id: "7" }],
      [NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS, { id: "7" }],
      [NamedEntityTag.HABIT, { id: "7" }],
      [NamedEntityTag.HABIT_STACK, { id: "7" }],
      [NamedEntityTag.CHORE, { id: "7" }],
      [NamedEntityTag.CHORE_STACK, { id: "7" }],
      [NamedEntityTag.BIG_PLAN, { id: "7" }],
      [NamedEntityTag.DIR, { dirId: "7" }],
      [NamedEntityTag.DOC, { docId: "7" }],
      [NamedEntityTag.JOURNAL, { id: "7" }],
      [NamedEntityTag.VACATION, { id: "7" }],
      [NamedEntityTag.TRAVEL_WISH, { id: "7" }],
      [NamedEntityTag.SMART_LIST, { id: "7" }],
      [NamedEntityTag.METRIC, { id: "7" }],
      [NamedEntityTag.PERSON, { id: "7" }],
    ];
    for (const [tag, params] of cases) {
      const path = workspacePathForEntityTag(tag, "7") as string;
      expect([path, resolve(path, params)]).toEqual([
        path,
        { entityType: tag, entityRefId: "7" },
      ]);
    }
  });

  it("finds a doc inside its folder", () => {
    expect(
      resolve("/app/workspace/apps/docs/3/doc/7", { dirId: "3", docId: "7" }),
    ).toEqual({ entityType: NamedEntityTag.DOC, entityRefId: "7" });
  });

  it("still reads the paths from before the apps had their own folder", () => {
    expect(resolve("/app/workspace/todos/7", { id: "7" })).toEqual({
      entityType: NamedEntityTag.TODO_TASK,
      entityRefId: "7",
    });
    expect(resolve("/app/workspace/vacations/7", { id: "7" })).toEqual({
      entityType: NamedEntityTag.VACATION,
      entityRefId: "7",
    });
  });

  it("reads the id from the path when the route does not name it", () => {
    expect(resolve("/app/workspace/apps/big-plans/9")).toEqual({
      entityType: NamedEntityTag.BIG_PLAN,
      entityRefId: "9",
    });
  });

  it("finds nothing on a page that is not one entity", () => {
    for (const path of [
      "/app/workspace/apps/todos/new",
      "/app/workspace/apps/time-plans/settings",
      "/app/workspace/apps/docs/settings",
      "/app/workspace/apps/docs/root-redirect",
      "/app/workspace/apps/docs/new",
      "/app/workspace/apps/vacations/vacation",
      "/app/workspace/apps/vacations/wish-list",
      "/app/workspace/apps/vacations/vacation/new-from-wish",
      "/app/workspace/apps/habits/habits/new",
      "/app/workspace/apps/smart-lists/no-parent",
      "/app/workspace/apps/big-plans/9/milestones/3",
      "/app/workspace/tools/gc",
    ]) {
      expect([path, resolve(path)]).toEqual([path, null]);
    }
  });

  it("finds nothing when the route names an id that is empty", () => {
    expect(resolve("/app/workspace/apps/docs/3", { dirId: "" })).toBeNull();
  });
});
