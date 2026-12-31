import type {
  ADate,
  UserStreak,
  UserStreakOverview,
} from "@jupiter/webapi-client";
import { Box } from "@mui/material";

import { StreakDaysText } from "#/core/gamification/component/streak-days-text";
import { StreakFlame } from "#/core/gamification/component/streak-flame";
import {
  streakDays,
  type StreakLayerState,
  streakLayerState,
  streakRunText,
  streakStatus,
} from "#/core/gamification/streaks";
import {
  strataColors,
  strataFonts,
  strataType,
} from "#/core/infra/component/strata-tokens";
import { useBigScreen } from "#/core/infra/component/use-big-screen";

/** The streaks of a user, now and at their best. */
export function StreakOverview(props: { overview: UserStreakOverview }) {
  const { today, any_task: anyTask, any_habit: anyHabit } = props.overview;
  const taskState = streakLayerState(anyTask, props.overview);
  const isBigScreen = useBigScreen();

  return (
    <Box sx={{ display: "flex", flexDirection: "column", gap: "24px" }}>
      <Box
        sx={{
          display: "grid",
          // A phone has no room to spare for one above the other.
          gridTemplateColumns:
            anyHabit && !isBigScreen ? "repeat(2, minmax(0, 1fr))" : undefined,
          gap: isBigScreen ? "24px" : "16px",
        }}
      >
        <Stat
          title="Any task"
          streak={anyTask}
          today={today}
          task={taskState}
          habit={anyHabit ? "off" : taskState}
        />
        {anyHabit && (
          <Stat
            title="Any habit"
            streak={anyHabit}
            today={today}
            task="off"
            habit={streakLayerState(anyHabit, props.overview)}
          />
        )}
      </Box>
      <Box
        component="p"
        sx={{ margin: 0, fontSize: 13, color: strataColors.textSecondary }}
      >
        {streakStatus(props.overview)}
      </Box>
    </Box>
  );
}

interface StatProps {
  title: string;
  streak: UserStreak;
  today: ADate;
  task: StreakLayerState;
  habit: StreakLayerState;
}

function Stat(props: StatProps) {
  const best = props.streak.best_run;
  return (
    <Box sx={{ display: "flex", gap: "14px" }}>
      <Box sx={{ paddingTop: "4px" }}>
        <StreakFlame size={32} task={props.task} habit={props.habit} />
      </Box>
      <Box>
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
        <StreakDaysText days={streakDays(props.streak)} size={32} />
        <Box sx={{ fontSize: 13, color: strataColors.textMuted }}>
          {best ? (
            <>
              Best {best.days},{" "}
              {/* On a phone the dates go on a line of their own, together. */}
              <Box component="span" sx={{ display: "inline-block" }}>
                {streakRunText(best, props.today)}
              </Box>
            </>
          ) : (
            "No days yet"
          )}
        </Box>
      </Box>
    </Box>
  );
}
