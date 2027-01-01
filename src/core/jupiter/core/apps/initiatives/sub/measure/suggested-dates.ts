import type { ADate } from "@jupiter/webapi-client";
import type { DateTime } from "luxon";

import { aDateToDate, dateToAdate } from "#/core/common/adate";
import type { SuggestedDate } from "#/core/common/suggested-date";
import type { InitiativeRange } from "#/core/apps/initiatives/sub/measure/target-draft";

const MONTHS_OFFERED = 3;
const QUARTERS_OFFERED = 4;

/** The ends of the next months and quarters of an initiative, and its own end. */
export function suggestedTargetDates(
  range: InitiativeRange,
  today: ADate,
): SuggestedDate[] {
  const from = aDateToDate(range.start > today ? range.start : today);
  const ends = (unit: "month" | "quarter", count: number, format: string) =>
    Array.from({ length: count }, (_, index) => {
      const end = from.plus({ [unit]: index }).endOf(unit) as DateTime<true>;
      return {
        date: dateToAdate(end),
        label: `End of ${end.toFormat(format, { locale: "en" })}`,
      };
    });
  return [
    ...ends("month", MONTHS_OFFERED, "LLLL yyyy"),
    ...ends("quarter", QUARTERS_OFFERED, "'Q'q yyyy"),
  ]
    .filter(({ date }) => date < range.end)
    .concat([{ date: range.end, label: "End of the initiative" }]);
}
