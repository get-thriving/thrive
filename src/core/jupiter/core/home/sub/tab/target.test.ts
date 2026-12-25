import { HomeTabTarget } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { homeTabTargetName } from "#/core/home/sub/tab/target";

describe("homeTabTargetName", () => {
  it("names each screen", () => {
    expect(homeTabTargetName(HomeTabTarget.BIG_SCREEN)).toBe("Big Screen");
    expect(homeTabTargetName(HomeTabTarget.SMALL_SCREEN)).toBe("Small Screen");
  });
});
