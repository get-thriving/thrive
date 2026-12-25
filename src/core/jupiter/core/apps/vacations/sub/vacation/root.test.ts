import type { ADate, Vacation } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { sortVacationsNaturally } from "#/core/apps/vacations/sub/vacation/root";

function vacation(name: string, start: string, end: string): Vacation {
  return {
    name,
    start_date: start as ADate,
    end_date: end as ADate,
  } as unknown as Vacation;
}

describe("sortVacationsNaturally", () => {
  it("puts the latest first, the longer first of those starting together", () => {
    const vacations = [
      vacation("spring", "2026-04-01", "2026-04-07"),
      vacation("summer short", "2026-07-01", "2026-07-07"),
      vacation("summer long", "2026-07-01", "2026-07-21"),
      vacation("summer again", "2026-07-01", "2026-07-21"),
    ];

    expect(sortVacationsNaturally(vacations).map((it) => it.name)).toEqual([
      "summer long",
      "summer again",
      "summer short",
      "spring",
    ]);
  });
});
