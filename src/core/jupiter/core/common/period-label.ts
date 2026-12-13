import type { ADate } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { aDateToDate } from "#/core/common/adate";

/**
 * A short name for a period, as a tree of periods shows it: "2026", "Q4 · Oct",
 * "November", "W47 · Nov 16", "Wed · Nov 18". A quarter or a week says where it
 * starts, not where it ends, which follows from it. A period with nothing
 * above it in the tree says its year too (`withYear`), as there is no year to
 * read it from.
 */
export function periodLabel(
  period: RecurringTaskPeriod,
  start: ADate,
  withYear: boolean = false,
): string {
  const from = aDateToDate(start).setLocale("en-US");
  const year = withYear ? ` ${from.year}` : "";
  const dayYear = withYear ? `, ${from.year}` : "";

  switch (period) {
    case RecurringTaskPeriod.YEARLY:
      return `${from.year}`;
    case RecurringTaskPeriod.QUARTERLY:
      return `Q${from.quarter} · ${from.toFormat("LLL")}${year}`;
    case RecurringTaskPeriod.MONTHLY:
      return `${from.toFormat("LLLL")}${year}`;
    case RecurringTaskPeriod.WEEKLY:
      return `W${from.weekNumber} · ${from.toFormat("LLL d")}${dayYear}`;
    case RecurringTaskPeriod.DAILY:
      return `${from.toFormat("ccc")} · ${from.toFormat("LLL d")}${dayYear}`;
  }
}
