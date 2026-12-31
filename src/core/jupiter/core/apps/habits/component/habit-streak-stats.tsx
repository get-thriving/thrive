import type { ADate, HabitStreak, StreakRun } from "@jupiter/webapi-client";
import { Box } from "@mui/material";

import { StreakDaysText } from "#/core/gamification/component/streak-days-text";
import { streakDateText, streakRunText } from "#/core/gamification/streaks";
import {
  strataColors,
  strataFonts,
  strataType,
} from "#/core/infra/component/strata-tokens";

interface HabitStreakStatsProps {
  streak: HabitStreak;
  today: ADate;
}

/** How long a habit has been kept up for, now and at its best. */
export function HabitStreakStats({ streak, today }: HabitStreakStatsProps) {
  return (
    <Box sx={{ display: "flex", gap: "10px" }}>
      <Stat title="Current" run={streak.current_run}>
        {(run) => `since ${streakDateText(run.start_date, today)}`}
      </Stat>
      <Stat title="Best" run={streak.best_run}>
        {(run) => streakRunText(run, today)}
      </Stat>
    </Box>
  );
}

interface StatProps {
  title: string;
  run?: StreakRun | null;
  children: (run: StreakRun) => string;
}

function Stat(props: StatProps) {
  return (
    <Box
      sx={{
        flex: 1,
        padding: "12px",
        border: `1px solid ${strataColors.line}`,
        borderRadius: "4px",
      }}
    >
      <Box
        sx={{
          fontFamily: strataFonts.mono,
          fontSize: strataType.label.size,
          lineHeight: `${strataType.label.lineHeight}px`,
          letterSpacing: strataType.label.letterSpacing,
          textTransform: "uppercase",
          color: strataColors.textMuted,
        }}
      >
        {props.title}
      </Box>
      <StreakDaysText days={props.run?.days ?? 0} size={28} />
      <Box
        sx={{ fontSize: 13, minHeight: "20px", color: strataColors.textMuted }}
      >
        {props.run && props.children(props.run)}
      </Box>
    </Box>
  );
}
