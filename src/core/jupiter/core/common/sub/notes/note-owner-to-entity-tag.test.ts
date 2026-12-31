import { NamedEntityTag } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { noteOwnerLinkToEntityTag } from "#/core/common/sub/notes/note-owner-to-entity-tag";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";

const NOT_NOTE_OWNERS = new Set<NamedEntityTag>([
  NamedEntityTag.OTHER,
  NamedEntityTag.HOME_TAB,
  NamedEntityTag.HOME_WIDGET,
  NamedEntityTag.BIG_PLAN_MILESTONE,
  NamedEntityTag.DIR,
  NamedEntityTag.TRAVEL_WISH,
  NamedEntityTag.CIRCLE,
  NamedEntityTag.SLACK_TASK,
  NamedEntityTag.EMAIL_TASK,
]);

describe("noteOwnerLinkToEntityTag", () => {
  it("reads the tag of every kind of entity a note may hang off", () => {
    for (const tag of Object.values(NamedEntityTag)) {
      if (NOT_NOTE_OWNERS.has(tag)) {
        continue;
      }
      expect(noteOwnerLinkToEntityTag(noteStdOwner(tag, "1"))).toBe(tag);
    }
  });

  it("refuses an owner it does not know", () => {
    for (const tag of NOT_NOTE_OWNERS) {
      expect(() => noteOwnerLinkToEntityTag(noteStdOwner(tag, "1"))).toThrow(
        `Unhandled note owner type: ${tag}`,
      );
    }
  });
});
