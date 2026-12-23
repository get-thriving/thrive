import { describe, expect, it } from "vitest";

import { parseNoteOwner } from "#/core/common/sub/notes/parse-note-owner";

describe("parseNoteOwner", () => {
  it("reads the type, purpose and id of the owner, in the server's order", () => {
    expect(parseNoteOwner("TodoTask:std:12")).toEqual({
      theType: "TodoTask",
      purpose: "std",
      refId: "12",
    });
  });

  it("refuses an owner that is not a link", () => {
    expect(() => parseNoteOwner("TodoTask:12")).toThrow(
      "Invalid note owner link: TodoTask:12",
    );
  });
});
