import type { Birthday, Occasion } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { sortOccasionsNaturally } from "#/core/apps/prm/sub/person/sub/occasion/root";

describe("sortOccasionsNaturally", () => {
  it("sorts by the day of the year", () => {
    const occasions = ["3 Nov", "14 Feb", "1 Jan", "20 Feb"].map(
      (date) => ({ date: date as Birthday }) as Occasion,
    );

    expect(sortOccasionsNaturally(occasions).map((it) => it.date)).toEqual([
      "1 Jan",
      "14 Feb",
      "20 Feb",
      "3 Nov",
    ]);
  });
});
