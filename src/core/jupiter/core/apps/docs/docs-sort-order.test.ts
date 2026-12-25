import { describe, expect, it } from "vitest";

import {
  DOCS_SORT_OPTIONS,
  DocsSortOrder,
  docsWithTags,
  sortDocsBy,
} from "#/core/apps/docs/docs-sort-order";
import { aTag } from "#/core/common/sub/tags/testing/tag";

const PLANS = {
  name: "Plans",
  created_time: "2026-06-01T09:00:00Z",
  last_modified_time: "2026-06-10T09:00:00Z",
  tags: [aTag("t", "Urgent")],
};
const NOTES = {
  name: "Notes",
  created_time: "2026-06-05T09:00:00Z",
  last_modified_time: "2026-06-02T09:00:00Z",
  tags: [],
};

describe("sortDocsBy", () => {
  it.each([
    [DocsSortOrder.CREATED_ASC, ["Plans", "Notes"]],
    [DocsSortOrder.CREATED_DESC, ["Notes", "Plans"]],
    [DocsSortOrder.MODIFIED_ASC, ["Notes", "Plans"]],
    [DocsSortOrder.MODIFIED_DESC, ["Plans", "Notes"]],
    [DocsSortOrder.NAME_ASC, ["Notes", "Plans"]],
    [DocsSortOrder.NAME_DESC, ["Plans", "Notes"]],
  ])("sorts by %s", (order, names) => {
    const entries = [{ item: PLANS }, { item: NOTES }];

    const sorted = sortDocsBy(entries, order, (entry) => entry.item);

    expect(sorted.map((entry) => entry.item.name)).toEqual(names);
    expect(entries[0].item).toBe(PLANS);
  });

  it("offers every order to pick", () => {
    expect(DOCS_SORT_OPTIONS.map((option) => option.value)).toEqual(
      Object.values(DocsSortOrder),
    );
  });
});

describe("docsWithTags", () => {
  it("keeps all with no tag picked", () => {
    expect(docsWithTags([PLANS, NOTES], [])).toEqual([PLANS, NOTES]);
  });

  it("keeps those with a tag picked", () => {
    expect(docsWithTags([PLANS, NOTES], ["t", "u"])).toEqual([PLANS]);
  });
});
