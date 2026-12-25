import { OccasionKind } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { occasionKindName } from "#/core/apps/prm/sub/person/sub/occasion/kind";

describe("occasionKindName", () => {
  it("names each kind, shorter on a small screen", () => {
    const all = [
      OccasionKind.BIRTHDAY,
      OccasionKind.ANNIVERSARY,
      OccasionKind.HOLIDAY,
      OccasionKind.OTHER,
    ];

    expect(all.map((kind) => occasionKindName(kind))).toEqual([
      "Birthday",
      "Anniversary",
      "Holiday",
      "Other",
    ]);
    expect(all.map((kind) => occasionKindName(kind, false))).toEqual([
      "Bday",
      "Anniv",
      "Holi",
      "Other",
    ]);
  });
});
