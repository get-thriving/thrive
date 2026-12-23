import { NamedEntityTag } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { workspacePathForEntityTag } from "#/core/common/workspace-entity-path";

describe("workspacePathForEntityTag", () => {
  it("points at the page of an entity", () => {
    expect(workspacePathForEntityTag(NamedEntityTag.TODO_TASK, "7")).toBe(
      "/app/workspace/apps/todos/7",
    );
    expect(workspacePathForEntityTag(NamedEntityTag.HABIT, "3")).toBe(
      "/app/workspace/apps/habits/habits/3",
    );
    expect(workspacePathForEntityTag(NamedEntityTag.EMAIL_TASK, "9")).toBe(
      "/app/workspace/push-integrations/email-tasks/9",
    );
  });

  it("points at the one working memory whatever its id", () => {
    expect(workspacePathForEntityTag(NamedEntityTag.WORKING_MEM, "1")).toBe(
      "/app/workspace/apps/working-mem",
    );
  });

  it("gives a path with the id for every tag that has a page", () => {
    for (const tag of Object.values(NamedEntityTag)) {
      const path = workspacePathForEntityTag(tag, "42");
      if (path === null || tag === NamedEntityTag.WORKING_MEM) {
        continue;
      }
      expect(path.startsWith("/app/workspace/")).toBe(true);
      expect(path.endsWith("/42")).toBe(true);
    }
  });

  it("gives nothing for a tag with no page of its own", () => {
    expect(workspacePathForEntityTag(NamedEntityTag.OTHER, "1")).toBeNull();
    expect(workspacePathForEntityTag(NamedEntityTag.HOME_TAB, "1")).toBeNull();
  });
});
