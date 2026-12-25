import type { Circle } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { sortCirclesNaturally } from "#/core/apps/prm/sub/circle/root";

describe("sortCirclesNaturally", () => {
  it("sorts by name, numbers by value and letters regardless of case", () => {
    const circles = ["work", "Family", "Club 10", "club 9"].map(
      (name) => ({ name }) as Circle,
    );

    expect(sortCirclesNaturally(circles).map((it) => it.name)).toEqual([
      "club 9",
      "Club 10",
      "Family",
      "work",
    ]);
  });
});
