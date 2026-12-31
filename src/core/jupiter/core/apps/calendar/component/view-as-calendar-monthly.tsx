import { Box, Typography } from "@mui/material";
import { DateTime } from "luxon";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { statsForSubperiod } from "#/core/apps/calendar/stats-for-subperiod";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import type { ViewAsProps } from "#/core/apps/calendar/component/shared";
import { ViewAsCalendarStatsCell } from "#/core/apps/calendar/component/shared";

export function ViewAsCalendarMonthly(props: ViewAsProps) {
  const isBigScreen = useBigScreen();

  const stats = props.stats;
  if (stats === undefined) {
    throw new Error("Stats are required");
  }

  const periodStartDate = DateTime.fromISO(props.periodStartDate);
  const daysInMonth = periodStartDate.daysInMonth;
  if (daysInMonth === undefined) {
    throw new Error("Could not determine days in month");
  }

  const days = Array.from({ length: daysInMonth }, (_, i) =>
    periodStartDate.startOf("month").plus({ days: i }),
  );

  return (
    <>
      <Typography variant="h5">
        Viewing {periodStartDate.toFormat("MMM yyyy")}
      </Typography>
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: "3rem 1fr 1fr 1fr 1fr 1fr 1fr 1fr",
          gridTemplateRows: "auto",
          gridGap: "0.25rem",
        }}
      >
        <Box sx={{ gridRowStart: 1, gridColumnStart: 1 }}>Day</Box>
        <Box sx={{ gridRowStart: 1, gridColumnStart: 2 }}>Mon</Box>
        <Box sx={{ gridRowStart: 1, gridColumnStart: 3 }}>Tue</Box>
        <Box sx={{ gridRowStart: 1, gridColumnStart: 4 }}>Wed</Box>
        <Box sx={{ gridRowStart: 1, gridColumnStart: 5 }}>Thu</Box>
        <Box sx={{ gridRowStart: 1, gridColumnStart: 6 }}>Fri</Box>
        <Box sx={{ gridRowStart: 1, gridColumnStart: 7 }}>Sat</Box>
        <Box sx={{ gridRowStart: 1, gridColumnStart: 8 }}>Sun</Box>

        {days.map((day, idx) => {
          const weekDay = day.weekday;
          // How many weeks, Monday to Sunday, the day is past the first of
          // the month. Not by ISO week numbers: they start again from 1 in
          // the last days of a December, and the first days of a January can
          // be in week 52 or 53 of the year before.
          const monthStartWeekday = periodStartDate.startOf("month").weekday;
          const weekOffset = Math.floor(
            (day.day - 1 + monthStartWeekday - 1) / 7,
          );

          return (
            <Box
              key={idx}
              sx={{
                gridRowStart: weekOffset + 2,
                gridColumnStart: weekDay === 7 ? 8 : weekDay + 1,
              }}
            >
              <ViewAsCalendarStatsCell
                label={day.toFormat("d")}
                forceColumn={isBigScreen}
                showCompact={!isBigScreen}
                stats={statsForSubperiod(
                  stats,
                  RecurringTaskPeriod.DAILY,
                  day.toISODate()!,
                )}
                calendarLocation={props.calendarLocation}
              />
            </Box>
          );
        })}
      </Box>
    </>
  );
}
