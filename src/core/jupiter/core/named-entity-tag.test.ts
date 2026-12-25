import { NamedEntityTag } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { entityTagName } from "#/core/named-entity-tag";

describe("entityTagName", () => {
  it("names every kind of entity, each differently", () => {
    const names = Object.values(NamedEntityTag).map(entityTagName);

    expect(names.every((name) => name.length > 0)).toBe(true);
    expect(new Set(names).size).toBe(names.length);
  });

  it("calls a dir a folder", () => {
    expect(entityTagName(NamedEntityTag.DIR)).toBe("Folder");
    expect(entityTagName(NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS)).toBe(
      "Schedule Event Full Days",
    );
  });
});
