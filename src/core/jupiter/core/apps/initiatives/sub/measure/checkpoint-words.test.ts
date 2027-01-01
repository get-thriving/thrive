import { InitiativeCheckpointState as State } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { checkpointWords } from "#/core/apps/initiatives/sub/measure/checkpoint-words";
import {
  TODAY,
  aCheckpointProgress,
} from "#/core/apps/initiatives/testing/initiative";

describe("checkpointWords", () => {
  it.each([
    ["metric", State.NEXT, { date: "2026-06-16" }, "Next, in 1 day"],
    ["metric", State.NEXT, { date: "2026-06-25" }, "Next, in 10 days"],
    ["metric", State.NEXT, { date: TODAY }, "Next, today"],
    ["metric", State.LATER, {}, "Later"],
    ["share", State.SKIPPED, {}, "Nothing was due"],
    [
      "metric",
      State.REACHED,
      { actual: 89.5, actual_on: "2026-02-22" },
      "89.5 on 22 Feb",
    ],
    [
      "metric",
      State.MISSED,
      { actual: 91, actual_on: "2025-12-22" },
      "91 on 22 Dec 2025",
    ],
    ["metric", State.MISSED, { actual: null }, "Nothing there"],
    [
      "share",
      State.REACHED,
      { actual: 58.3333, done_cnt: 14, total_cnt: 24 },
      "14 of 24, 58.33%",
    ],
    ["times", State.MISSED, { actual: 12 }, "12"],
  ] as const)("of a %s that is %s", (kind, state, progress, words) => {
    const checkpoint = {
      ...aCheckpointProgress(90, "2026-03-01", state),
      ...progress,
    };
    expect(checkpointWords(kind as never, checkpoint, TODAY)).toBe(words);
  });
});
