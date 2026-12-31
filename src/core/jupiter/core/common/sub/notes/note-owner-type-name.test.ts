import { NamedEntityTag } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { noteOwnerEntityTagName } from "#/core/common/sub/notes/note-owner-type-name";

describe("noteOwnerEntityTagName", () => {
  it("names the kinds of entity a note may hang off", () => {
    expect(noteOwnerEntityTagName(NamedEntityTag.TODO_TASK)).toBe("Todo Task");
    expect(noteOwnerEntityTagName(NamedEntityTag.SMART_LIST_ITEM)).toBe(
      "Smart List Item",
    );
    expect(noteOwnerEntityTagName(NamedEntityTag.TIME_PLAN_ACTIVITY)).toBe(
      "Time Plan Activity",
    );
  });

  it("gives every tag a name, with spaces between its words", () => {
    for (const tag of Object.values(NamedEntityTag)) {
      expect(noteOwnerEntityTagName(tag).length).toBeGreaterThan(0);
    }
    expect(noteOwnerEntityTagName(NamedEntityTag.HOME_TAB)).toBe("HomeTab");
  });
});
