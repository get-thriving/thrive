import { describe, expect, it } from "vitest";

import { RAIL_DESTINATIONS } from "#/core/infra/component/shell/rail-destinations";
import {
  RAIL_ENTRIES,
  RAIL_MORE_GROUPS,
} from "#/core/infra/component/shell/rail-entries";

describe("RAIL_DESTINATIONS", () => {
  it("is every place the rail leads to but home", () => {
    const tos = RAIL_DESTINATIONS.map((entry) => entry.to);

    expect(tos).not.toContain("/app/workspace");
    expect(RAIL_DESTINATIONS.length).toBe(
      RAIL_ENTRIES.filter((entry) => entry.exact !== true).length +
        RAIL_MORE_GROUPS.reduce((sum, group) => sum + group.entries.length, 0),
    );
  });
});
