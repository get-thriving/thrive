import { describe, expect, it } from "vitest";

import {
  STRATA_COLUMNS_TOP,
  STRATA_PHONE_BAR_HEIGHT_PX,
} from "#/core/infra/component/layout/strata-columns-top";

describe("where the columns start", () => {
  it("is below the bar, which a phone can set", () => {
    expect(STRATA_COLUMNS_TOP.startsWith("var(--strata-columns-top,")).toBe(
      true,
    );
    expect(STRATA_PHONE_BAR_HEIGHT_PX).toBe(56);
  });
});
