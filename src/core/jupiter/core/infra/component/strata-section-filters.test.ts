import { describe, expect, it } from "vitest";

import { STRATA_SECTION_FILTERS } from "#/core/infra/component/strata-section-filters";

describe("STRATA_SECTION_FILTERS", () => {
  it("has nothing collapsed, expanded or split by default", () => {
    expect(STRATA_SECTION_FILTERS.parse({})).toEqual({
      collapsed: [],
      expanded: [],
      split: [],
    });
    expect(STRATA_SECTION_FILTERS.parse({ split: ["notes"] }).split).toEqual([
      "notes",
    ]);
  });
});
