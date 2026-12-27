import { OccasionKind } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  occasionPutBackUpdateArgs,
  occasionSyncChanges,
} from "#/core/apps/prm/sub/person/sub/occasion/sync-changes";
import { anOccasion } from "#/core/apps/prm/testing/prm";

const MOVED = (() => {
  const occasion = anOccasion("o1", "20 Jun");
  return {
    ...occasion,
    kind: OccasionKind.HOLIDAY,
    synced: {
      ...occasion.synced,
      name: "Birthday" as never,
      date: "1 Nov" as never,
    },
  };
})();

describe("occasionSyncChanges", () => {
  it("is nothing for an occasion in sync", () => {
    expect(occasionSyncChanges(anOccasion("o1", "20 Jun"))).toEqual([]);
  });

  it("says each field its tasks have that it no longer does", () => {
    expect(occasionSyncChanges(MOVED)).toEqual([
      { what: "Name", from: "Birthday", to: "Occasion o1" },
      { what: "Kind", from: "Birthday", to: "Holiday" },
      { what: "Date", from: "1 Nov", to: "20 Jun" },
    ]);
  });
});

describe("occasionPutBackUpdateArgs", () => {
  it("puts back what its tasks were made from, and nothing else", () => {
    expect(occasionPutBackUpdateArgs(MOVED)).toMatchObject({
      ref_id: "o1",
      name: { should_change: true, value: "Birthday" },
      kind: { should_change: true, value: OccasionKind.BIRTHDAY },
      date: { should_change: true, value: "1 Nov" },
      schedulability: { should_change: false },
    });
  });
});
