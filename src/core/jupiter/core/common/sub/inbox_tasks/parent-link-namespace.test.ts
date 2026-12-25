import { describe, expect, it } from "vitest";

import {
  ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES,
  entityLinkRefIdFromWire,
  HABIT,
  parentLinkNamespaceFromEntityLinkWire,
  TODO_TASK,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";

describe("parent link namespaces", () => {
  it("are the type and purpose of an owner, one for each source", () => {
    expect(TODO_TASK).toBe("TodoTask:std");
    expect(ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES).toHaveLength(13);
    expect(new Set(ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES).size).toBe(13);
    for (const namespace of ALL_INBOX_TASK_SOURCE_PARENT_LINK_NAMESPACES) {
      expect(namespace).toMatch(/^[A-Za-z]+:std$/u);
    }
  });

  it("reads the namespace and the id of an owner link", () => {
    expect(parentLinkNamespaceFromEntityLinkWire("Habit:std:12")).toBe(HABIT);
    expect(parentLinkNamespaceFromEntityLinkWire("a:b:std:12")).toBe("a:b:std");
    expect(entityLinkRefIdFromWire("Habit:std:12")).toBe("12");
  });

  it("refuses a link with a part missing", () => {
    expect(() => parentLinkNamespaceFromEntityLinkWire("Habit:12")).toThrow(
      "Invalid entity link for parent namespace: Habit:12",
    );
    expect(() => entityLinkRefIdFromWire("Habit:12")).toThrow(
      "Invalid entity link: Habit:12",
    );
  });
});
