import { NamedEntityTag } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  workspaceEntityPlace,
  workspacePathForEntityTag,
} from "#/core/common/workspace-entity-path";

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

describe("workspaceEntityPlace", () => {
  it("names what the entity is", () => {
    expect(workspaceEntityPlace(NamedEntityTag.DIR, "4")).toEqual({
      path: "/app/workspace/apps/docs/4",
      label: "Folder",
    });
  });

  it("puts an entity that lives under another under its parent", () => {
    expect(workspaceEntityPlace(NamedEntityTag.OCCASION, "2", "8")).toEqual({
      path: "/app/workspace/apps/prm/persons/8/occasions/2",
      label: "Occasion",
    });
    expect(
      workspaceEntityPlace(NamedEntityTag.BIG_PLAN_MILESTONE, "5", "3"),
    ).toEqual({
      path: "/app/workspace/apps/big-plans/3/milestones/5",
      label: "Big Plan Milestone",
    });
  });

  it("has no page for such an entity when its parent is not known", () => {
    expect(workspaceEntityPlace(NamedEntityTag.OCCASION, "2")).toBeNull();
    expect(
      workspacePathForEntityTag(NamedEntityTag.BIG_PLAN_MILESTONE, "5", null),
    ).toBeNull();
  });
});
