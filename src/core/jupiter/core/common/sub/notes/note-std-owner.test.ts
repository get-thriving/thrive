import { NamedEntityTag } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import { parseNoteOwner } from "#/core/common/sub/notes/parse-note-owner";

describe("noteStdOwner", () => {
  it("writes the standard owner link of an entity", () => {
    const owner = noteStdOwner(NamedEntityTag.HABIT, "5");

    expect(owner).toBe("Habit:std:5");
    expect(parseNoteOwner(owner)).toEqual({
      theType: "Habit",
      purpose: "std",
      refId: "5",
    });
  });
});
