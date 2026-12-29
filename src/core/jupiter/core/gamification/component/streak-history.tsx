import type {
  UserStreakAtDate,
  UserStreakHistory,
  UserStreakOverview,
} from "@jupiter/webapi-client";
import { Box } from "@mui/material";

import { aDateToDate } from "#/core/common/adate";
import { StreakDayCell } from "#/core/gamification/component/streak-day-cell";
import { StreakLegend } from "#/core/gamification/component/streak-legend";
import { daysText, streakDayKind } from "#/core/gamification/streaks";
import {
  strataColors,
  strataFonts,
} from "#/core/infra/component/strata-tokens";

const CELL_SIZE = 20;
const CELL_GAP = 4;
const MONTH_HEIGHT = 16;

interface StreakHistoryProps {
  overview: UserStreakOverview;
  history: UserStreakHistory;
}

/** The last weeks of the streaks, a column for each. */
export function StreakHistory(props: StreakHistoryProps) {
  const weeks: UserStreakAtDate[][] = [];
  // The days start on a Monday.
  for (let idx = 0; idx < props.history.days.length; idx += 7) {
    weeks.push(props.history.days.slice(idx, idx + 7));
  }
  const months = weeks.map((week) => aDateToDate(week[0].date).toFormat("LLL"));
  const doneCnt = props.history.days.filter((d) => d.inbox_task_cnt > 0).length;

  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        gap: "14px",
        minWidth: 0,
      }}
    >
      <Box
        role="img"
        aria-label={`Last ${weeks.length} weeks: something done on ${daysText(doneCnt)} of ${props.history.days.length}`}
        sx={{
          display: "flex",
          gap: `${CELL_GAP}px`,
          overflowX: "auto",
          // Room for the outline of today.
          padding: "0 4px 4px 0",
          fontFamily: strataFonts.mono,
          fontSize: 11,
          color: strataColors.textMuted,
        }}
      >
        <Column>
          {["M", "", "W", "", "F", "", "S"].map((name, idx) => (
            <Box
              key={idx}
              sx={{ height: CELL_SIZE, lineHeight: `${CELL_SIZE}px` }}
            >
              {name}
            </Box>
          ))}
        </Column>
        {weeks.map((week, idx) => (
          <Column
            key={week[0].date}
            month={months[idx] === months[idx - 1] ? undefined : months[idx]}
          >
            {week.map((day) => (
              <Box
                key={day.date}
                title={aDateToDate(day.date).toFormat("d LLLL")}
              >
                <StreakDayCell
                  kind={streakDayKind(day, props.overview)}
                  size={CELL_SIZE}
                  isToday={day.date === props.overview.today}
                />
              </Box>
            ))}
          </Column>
        ))}
      </Box>
      <StreakLegend withHabits={Boolean(props.overview.any_habit)} />
    </Box>
  );
}

function Column(props: { month?: string; children: React.ReactNode }) {
  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        gap: `${CELL_GAP}px`,
        minWidth: CELL_SIZE,
      }}
    >
      <Box
        sx={{
          height: MONTH_HEIGHT,
          width: CELL_SIZE,
          lineHeight: `${MONTH_HEIGHT}px`,
          whiteSpace: "nowrap",
        }}
      >
        {props.month}
      </Box>
      {props.children}
    </Box>
  );
}
