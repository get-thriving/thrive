import { describe, expect, it } from "vitest";

import {
  strataPanelViewId,
  strataPanelViewsPanelId,
} from "#/core/infra/strata/strata-panel-view-id";

describe("panel view ids", () => {
  it("names a view by its panel's place and itself", () => {
    expect(strataPanelViewId("leaf", "history")).toBe("leaf-history");
    expect(strataPanelViewId("trunk", "access")).toBe("trunk-access");
    expect(strataPanelViewsPanelId("branch")).toBe("branch-views");
  });
});
