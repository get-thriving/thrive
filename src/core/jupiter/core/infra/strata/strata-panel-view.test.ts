import { describe, expect, it } from "vitest";

import { STRATA_PANEL_VIEWS } from "#/core/infra/strata/strata-panel-view";

describe("STRATA_PANEL_VIEWS", () => {
  it("is every view once, in the order of the header's buttons", () => {
    expect(STRATA_PANEL_VIEWS).toEqual(["publish", "access", "history"]);
  });
});
