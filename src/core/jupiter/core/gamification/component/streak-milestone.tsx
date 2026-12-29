import type {
  UserStreakAtDate,
  UserStreakHistory,
  UserStreakOverview,
} from "@jupiter/webapi-client";
import { Box, Button, Dialog } from "@mui/material";
import { useEffect, useState } from "react";
import { Link, useFetcher } from "react-router";

import { aDateToDate } from "#/core/common/adate";
import { StreakDayCell } from "#/core/gamification/component/streak-day-cell";
import { StreakFlame } from "#/core/gamification/component/streak-flame";
import { milestoneOf, type ScoreAction } from "#/core/gamification/scores";
import {
  daysText,
  streakDayKind,
  streakDays,
  streakPausedDays,
} from "#/core/gamification/streaks";
import {
  strataColors,
  strataFonts,
} from "#/core/infra/component/strata-tokens";
import { useBigScreen } from "#/core/infra/component/use-big-screen";

const PAGE = "/app/workspace/gamification";

// How many weeks of days to show at most, with the current one.
const MAX_WEEKS = 6;

interface StreakMilestoneProps {
  scoreAction: ScoreAction | undefined;
}

/** Celebrates a streak that has just got to a round number of days. */
export function StreakMilestone({ scoreAction }: StreakMilestoneProps) {
  const isBigScreen = useBigScreen();
  const [closed, setClosed] = useState<ScoreAction>();
  const { load, data } = useFetcher<{
    userStreakHistory?: UserStreakHistory | null;
  }>();
  const overview = scoreAction && milestoneOf(scoreAction);
  const isMilestone = overview !== undefined;

  useEffect(() => {
    if (isMilestone) {
      load(PAGE);
    }
  }, [isMilestone, load]);

  if (!overview) {
    return null;
  }

  const run = overview.any_task.current_run!;
  const habitDays = overview.any_habit ? streakDays(overview.any_habit) : 0;
  const pausedDays = streakPausedDays(run);
  const close = () => setClosed(scoreAction);

  return (
    <Dialog
      open={closed !== scoreAction}
      onClose={close}
      fullScreen={!isBigScreen}
      aria-labelledby="streak-milestone-title"
    >
      <Box
        sx={{
          display: "flex",
          flexDirection: "column",
          gap: "32px",
          boxSizing: "border-box",
          width: isBigScreen ? 390 : "auto",
          minHeight: isBigScreen ? undefined : "100%",
          padding: isBigScreen
            ? "32px 24px 24px"
            : "calc(env(safe-area-inset-top) + 48px) 24px calc(env(safe-area-inset-bottom) + 32px)",
        }}
      >
        <Box
          sx={{
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: "14px",
            textAlign: "center",
          }}
        >
          <Box
            sx={{
              "@media (prefers-reduced-motion: no-preference)": {
                animation: "streak-milestone-grow 0.35s ease-out",
              },
              "@keyframes streak-milestone-grow": {
                from: { transform: "scale(0.86)" },
                to: { transform: "none" },
              },
            }}
          >
            <StreakFlame
              size={132}
              task="lit"
              habit={
                overview.any_habit && !overview.any_habit.has_today
                  ? "open"
                  : "lit"
              }
            />
          </Box>
          <Box
            component="h2"
            id="streak-milestone-title"
            sx={{
              margin: 0,
              fontSize: 34,
              lineHeight: "40px",
              fontWeight: 600,
              letterSpacing: "-0.02em",
            }}
          >
            {daysText(run.days)} in a row
          </Box>
          <Box
            sx={{
              fontSize: 15,
              lineHeight: "22px",
              color: strataColors.textSecondary,
            }}
          >
            {habitDays > 0 && <div>{habitDays} in a row with a habit.</div>}
            {pausedDays > 0 && (
              <div>Paused for {daysText(pausedDays)} of vacation.</div>
            )}
          </Box>
        </Box>
        {data?.userStreakHistory && (
          <RunDays overview={overview} days={data.userStreakHistory.days} />
        )}
        <Box
          sx={{
            marginTop: "auto",
            display: "flex",
            flexDirection: "column",
            gap: "10px",
          }}
        >
          <Button variant="contained" size="large" onClick={close}>
            Continue
          </Button>
          <Button
            variant="outlined"
            size="large"
            component={Link}
            to={PAGE}
            onClick={close}
          >
            See streaks
          </Button>
        </Box>
      </Box>
    </Dialog>
  );
}

/** The days of the current run, by week, or the last of them if it is long. */
function RunDays(props: {
  overview: UserStreakOverview;
  days: UserStreakAtDate[];
}) {
  const run = props.overview.any_task.current_run!;
  const weeksCnt = Math.ceil(props.days.length / 7);
  const recent = props.days.slice(Math.max(0, weeksCnt - MAX_WEEKS) * 7);
  const days = recent.filter((day) => day.date >= run.start_date);

  return (
    <Box
      role="img"
      aria-label={`The days of the streak since ${aDateToDate(days[0].date).toFormat("d LLLL")}`}
      sx={{
        display: "grid",
        gridTemplateColumns: "repeat(7, minmax(0, 1fr))",
        gap: "8px",
        justifyItems: "center",
        fontFamily: strataFonts.mono,
        fontSize: 11,
        lineHeight: "16px",
        color: strataColors.textMuted,
      }}
    >
      {["M", "T", "W", "T", "F", "S", "S"].map((name, idx) => (
        <span key={idx}>{name}</span>
      ))}
      {days.map((day, idx) => (
        <Box
          key={day.date}
          sx={
            idx === 0
              ? { gridColumnStart: aDateToDate(day.date).weekday }
              : undefined
          }
        >
          <StreakDayCell
            kind={streakDayKind(day, props.overview)}
            size={32}
            isToday={day.date === props.overview.today}
          />
        </Box>
      ))}
    </Box>
  );
}
