import type {
  UserStreakAtDate,
  UserStreakOverview,
} from "@jupiter/webapi-client";
import { Box } from "@mui/material";

import type { WidgetProps } from "#/core/home/component/common";
import { StreakDayCell } from "#/core/gamification/component/streak-day-cell";
import { StreakDaysText } from "#/core/gamification/component/streak-days-text";
import { StreakFlame } from "#/core/gamification/component/streak-flame";
import {
  streakDayKind,
  type StreakDayKind,
  streakDays,
  streakLayerState,
  streakStatus,
} from "#/core/gamification/streaks";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import {
  strataColors,
  strataFonts,
} from "#/core/infra/component/strata-tokens";

export function GamificationStreakWidget(props: WidgetProps) {
  const overview = props.streakOverview!;
  const { any_task: anyTask, any_habit: anyHabit } = overview;
  const habit = anyHabit ?? anyTask;

  return (
    <>
      <StandardDivider title="Streak" size="large" />
      <Box
        sx={{
          display: "flex",
          flexDirection: "column",
          gap: "12px",
          padding: "0 4px",
        }}
      >
        <Box sx={{ display: "flex", alignItems: "center", gap: "14px" }}>
          <StreakFlame
            size={52}
            task={streakLayerState(anyTask, overview)}
            habit={streakLayerState(habit, overview)}
          />
          <Box sx={{ minWidth: 0 }}>
            <StreakDaysText days={streakDays(anyTask)} size={36} />
            {anyHabit && (
              <Box sx={{ fontSize: 14, lineHeight: "20px" }}>
                <Box
                  component="span"
                  sx={{ fontWeight: 600, fontVariantNumeric: "tabular-nums" }}
                >
                  {streakDays(anyHabit)}
                </Box>{" "}
                with a habit
              </Box>
            )}
          </Box>
          <Box
            sx={{
              marginLeft: "auto",
              textAlign: "right",
              fontFamily: strataFonts.mono,
              fontSize: 12,
              lineHeight: "20px",
              color: strataColors.textMuted,
            }}
          >
            <div>best {anyTask.best_run?.days ?? 0}</div>
            {anyHabit && <div>habit best {anyHabit.best_run?.days ?? 0}</div>}
          </Box>
        </Box>
        <StreakWeek overview={overview} days={props.streakHistory!.days} />
        <Box
          component="p"
          sx={{
            margin: 0,
            fontSize: 13,
            lineHeight: "20px",
            color: strataColors.textSecondary,
          }}
        >
          {streakStatus(overview)}
        </Box>
      </Box>
    </>
  );
}

const WEEKDAYS = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
];

const KIND_NAMES: Record<StreakDayKind, string> = {
  habit: "done",
  task: "a task done, no habit",
  vacation: "vacation",
  missed: "missed",
  open: "nothing done yet",
  future: "to come",
};

function StreakWeek(props: {
  overview: UserStreakOverview;
  days: UserStreakAtDate[];
}) {
  // The days start on a Monday and end today, so this is where its week is.
  const today = (props.days.length - 1) % 7;
  const week = props.days.slice(props.days.length - 1 - today);
  const kinds = WEEKDAYS.map((_, idx) =>
    idx <= today ? streakDayKind(week[idx], props.overview) : "future",
  );

  return (
    <Box
      role="img"
      aria-label={`This week: ${kinds
        .slice(0, today + 1)
        .map((kind, idx) => `${WEEKDAYS[idx]} ${KIND_NAMES[kind]}`)
        .join(", ")}`}
      sx={{
        display: "grid",
        gridTemplateColumns: "repeat(7, minmax(0, 1fr))",
        gap: "8px",
      }}
    >
      {kinds.map((kind, idx) => (
        <Box
          key={WEEKDAYS[idx]}
          sx={{
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: "4px",
            fontFamily: strataFonts.mono,
            fontSize: 11,
            lineHeight: "16px",
            fontWeight: idx === today ? 500 : 400,
            color: idx === today ? strataColors.amber : strataColors.textMuted,
          }}
        >
          {WEEKDAYS[idx][0]}
          <StreakDayCell kind={kind} size={28} isToday={idx === today} />
        </Box>
      ))}
    </Box>
  );
}
