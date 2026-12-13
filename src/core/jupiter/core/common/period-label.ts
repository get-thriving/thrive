import type { ADate } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { aDateToDate } from "#/core/common/adate";

/**
 * A short name for a period, as a tree of periods shows it: "2026",
 * "Q4 · Oct–Dec", "November", "W47 · Nov 16–22", "Wed · Nov 18". A period with
 * nothing above it in the tree says its year too (`withYear`), as there is no
 * year to read it from.
 */
export function periodLabel(
  period: RecurringTaskPeriod,
  start: ADate,
  end: ADate,
  withYear: boolean = false,
): string {
  const from = aDateToDate(start).setLocale("en-US");
  const to = aDateToDate(end).setLocale("en-US");
  const year = withYear ? `, ${from.year}` : "";

  switch (period) {
    case RecurringTaskPeriod.YEARLY:
      return `${from.year}`;
    case RecurringTaskPeriod.QUARTERLY:
      return `Q${from.quarter} · ${from.toFormat("LLL")}–${to.toFormat("LLL")}${year}`;
    case RecurringTaskPeriod.MONTHLY:
      return `${from.toFormat("LLLL")}${withYear ? ` ${from.year}` : ""}`;
    case RecurringTaskPeriod.WEEKLY: {
      const days =
        from.month === to.month
          ? `${from.toFormat("LLL d")}–${to.toFormat("d")}`
          : `${from.toFormat("LLL d")}–${to.toFormat("LLL d")}`;
      return `W${from.weekNumber} · ${days}${year}`;
    }
    case RecurringTaskPeriod.DAILY:
      return `${from.toFormat("ccc")} · ${from.toFormat("LLL d")}${year}`;
  }
}
