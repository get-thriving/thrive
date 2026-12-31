import type { Contact, Tag } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { smartListItemsWith } from "#/core/apps/smart_lists/sub/item/shown";
import { aSmartListItem } from "#/core/apps/smart_lists/testing/smart-list-item";

const READ = aSmartListItem("1", { is_done: true });
const UNREAD = aSmartListItem("2");
const LINKS = {
  genericTagsByItemRefId: { "1": [{ ref_id: "t1" } as Tag] },
  contactsByItemRefId: { "2": [{ ref_id: "c1" } as Contact] },
};

function shown(picked: {
  done?: boolean[];
  tags?: string[];
  contacts?: string[];
}) {
  return smartListItemsWith([READ, UNREAD], LINKS, {
    done: picked.done ?? [],
    tags: picked.tags ?? [],
    contacts: picked.contacts ?? [],
  }).map((item) => item.ref_id);
}

describe("smartListItemsWith", () => {
  it("lets every item through with nothing picked", () => {
    expect(shown({})).toEqual(["1", "2"]);
  });

  it("keeps the items done or not, as picked", () => {
    expect(shown({ done: [true] })).toEqual(["1"]);
    expect(shown({ done: [false] })).toEqual(["2"]);
    expect(shown({ done: [true, false] })).toEqual(["1", "2"]);
  });

  it("keeps the items with a tag and a contact picked", () => {
    expect(shown({ tags: ["t1"] })).toEqual(["1"]);
    expect(shown({ contacts: ["c1"] })).toEqual(["2"]);
    expect(shown({ tags: ["t1"], contacts: ["c1"] })).toEqual([]);
  });
});
