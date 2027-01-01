import { expect, it } from "vitest";

import { initiativeTimePassed } from "#/core/apps/initiatives/time-passed";

const JUNE = { start_date: "2026-06", end_date: "2026-06" };
const YEAR = { start_date: "2026-01", end_date: "2026-12" };

it.each([
  [YEAR, "2025-12-31", 0, "Starts in 1 day", "52 weeks long"],
  [YEAR, "2026-01-01", 0, "0 days in", "52 weeks left"],
  [YEAR, "2026-06-15", 45, "24 weeks in", "29 weeks left"],
  [JUNE, "2026-06-16", 50, "2 weeks in", "2 weeks left"],
  [JUNE, "2026-06-30", 97, "4 weeks in", "1 day left"],
  [JUNE, "2026-07-01", 100, "4 weeks long", "Ended 1 day ago"],
  [JUNE, "2026-08-01", 100, "4 weeks long", "Ended 5 weeks ago"],
])("on a day of %o, %s", (initiative, today, percent, passed, left) => {
  const time = initiativeTimePassed(initiative, today);
  expect({ ...time, percent: Math.round(time.percent) }).toEqual({
    percent,
    passed,
    left,
  });
});
