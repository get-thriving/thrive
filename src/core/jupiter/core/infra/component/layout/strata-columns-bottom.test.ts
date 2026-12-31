import { describe, expect, it } from "vitest";

import { STRATA_COLUMNS_BOTTOM } from "#/core/infra/component/layout/strata-columns-bottom";

describe("STRATA_COLUMNS_BOTTOM", () => {
  it("is above the banner and the footer, nothing when they are not there", () => {
    expect(STRATA_COLUMNS_BOTTOM).toContain("var(--env-banner-height, 0px)");
    expect(STRATA_COLUMNS_BOTTOM).toContain("var(--strata-footer-height, 0px)");
  });
});
