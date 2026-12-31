import type { TravelWish } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { sortTravelWishesNaturally } from "#/core/apps/vacations/sub/travel_wish/root";

describe("sortTravelWishesNaturally", () => {
  it("sorts by name", () => {
    const wishes = ["Tokyo", "Lisbon", "Tokyo", "Cairo"].map(
      (name) => ({ name }) as TravelWish,
    );

    expect(sortTravelWishesNaturally(wishes).map((it) => it.name)).toEqual([
      "Cairo",
      "Lisbon",
      "Tokyo",
      "Tokyo",
    ]);
  });
});
