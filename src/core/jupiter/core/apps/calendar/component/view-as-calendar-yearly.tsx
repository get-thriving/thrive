import { Box, Typography } from "@mui/material";
import { DateTime } from "luxon";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { statsForSubperiod } from "#/core/apps/calendar/stats-for-subperiod";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import type { ViewAsProps } from "#/core/apps/calendar/component/shared";
import {
  ViewAsCalendarGoToCell,
  ViewAsCalendarStatsCell,
} from "#/core/apps/calendar/component/shared";

export function ViewAsCalendarYearly(props: ViewAsProps) {
  const isBigScreen = useBigScreen();

  if (props.stats === undefined) {
    throw new Error("Stats are required");
  }

  const periodStartDate = DateTime.fromISO(props.periodStartDate);

  return (
    <>
      <Typography variant="h5">Viewing {periodStartDate.year}</Typography>
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: "3rem 1fr 1fr 1fr",
          gridTemplateRows: "min-content min-content min-content min-content",
          gridGap: "0.25rem",
        }}
      >
        <Box sx={{ gridRowStart: 1, gridColumnStart: 1 }}>
          <ViewAsCalendarGoToCell
            label="Q1"
            period={RecurringTaskPeriod.QUARTERLY}
            periodStart={`${periodStartDate.year}-01-01`}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 1, gridColumnStart: 2 }}>
          <ViewAsCalendarStatsCell
            label="Jan"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-01-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 1, gridColumnStart: 3 }}>
          <ViewAsCalendarStatsCell
            label="Feb"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-02-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 1, gridColumnStart: 4 }}>
          <ViewAsCalendarStatsCell
            label="Mar"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-03-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 2, gridColumnStart: 1 }}>
          <ViewAsCalendarGoToCell
            label="Q2"
            period={RecurringTaskPeriod.QUARTERLY}
            periodStart={`${periodStartDate.year}-04-01`}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 2, gridColumnStart: 2 }}>
          <ViewAsCalendarStatsCell
            label="Apr"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-04-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 2, gridColumnStart: 3 }}>
          <ViewAsCalendarStatsCell
            label="May"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-05-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 2, gridColumnStart: 4 }}>
          <ViewAsCalendarStatsCell
            label="Jun"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-06-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 3, gridColumnStart: 1 }}>
          <ViewAsCalendarGoToCell
            label="Q3"
            period={RecurringTaskPeriod.QUARTERLY}
            periodStart={`${periodStartDate.year}-07-01`}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 3, gridColumnStart: 2 }}>
          <ViewAsCalendarStatsCell
            label="Jul"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-07-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 3, gridColumnStart: 3 }}>
          <ViewAsCalendarStatsCell
            label="Aug"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-08-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 3, gridColumnStart: 4 }}>
          <ViewAsCalendarStatsCell
            label="Sep"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-09-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 4, gridColumnStart: 1 }}>
          <ViewAsCalendarGoToCell
            label="Q4"
            period={RecurringTaskPeriod.QUARTERLY}
            periodStart={`${periodStartDate.year}-10-01`}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 4, gridColumnStart: 2 }}>
          <ViewAsCalendarStatsCell
            label="Oct"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-10-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 4, gridColumnStart: 3 }}>
          <ViewAsCalendarStatsCell
            label="Nov"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-11-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>

        <Box sx={{ gridRowStart: 4, gridColumnStart: 4 }}>
          <ViewAsCalendarStatsCell
            label="Dec"
            forceColumn={isBigScreen}
            showCompact={!isBigScreen}
            stats={statsForSubperiod(
              props.stats,
              RecurringTaskPeriod.MONTHLY,
              `${periodStartDate.year}-12-01`,
            )}
            calendarLocation={props.calendarLocation}
          />
        </Box>
      </Box>
    </>
  );
}
