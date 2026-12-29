import type {
  UserStreakAtDate,
  UserStreakHistory,
  UserStreakOverview,
} from "@jupiter/webapi-client";
import { Box, Button, Dialog } from "@mui/material";
import { useEffect, useState } from "react";
import { Link, useFetcher } from "react-router";

import { aDateToDate } from "#/core/common/adate";
import { StreakCountUp } from "#/core/gamification/component/streak-count-up";
import { StreakDayCell } from "#/core/gamification/component/streak-day-cell";
import {
  newStreakDayOf,
  type ScoreAction,
  scoreText,
} from "#/core/gamification/scores";
import {
  daysText,
  isStreakMilestone,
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

interface StreakCelebrationProps {
  scoreAction: ScoreAction | undefined;
}

/**
 * Celebrates a streak that has just got one day longer, over the page and until
 * it is dismissed. A round number of days gets the days that made it too.
 */
export function StreakCelebration({ scoreAction }: StreakCelebrationProps) {
  const isBigScreen = useBigScreen();
  // Kept here, so that another action right after does not take it away.
  const [celebrated, setCelebrated] = useState<ScoreAction>();
  const [open, setOpen] = useState(false);
  const { load, data } = useFetcher<{
    userStreakHistory?: UserStreakHistory | null;
  }>();

  useEffect(() => {
    const overview = scoreAction && newStreakDayOf(scoreAction);
    if (!overview) {
      return;
    }
    setCelebrated(scoreAction);
    setOpen(true);
    if (isStreakMilestone(streakDays(overview.any_task))) {
      load(PAGE);
    }
  }, [load, scoreAction]);

  const overview = celebrated && newStreakDayOf(celebrated);
  if (!overview) {
    return null;
  }

  const run = overview.any_task.current_run!;
  const isMilestone = isStreakMilestone(run.days);
  const habitDays = overview.any_habit ? streakDays(overview.any_habit) : 0;
  const pausedDays = isMilestone ? streakPausedDays(run) : 0;
  const close = () => setOpen(false);

  return (
    <Dialog
      open={open}
      onClose={close}
      fullScreen={!isBigScreen}
      aria-labelledby="streak-celebration-title"
    >
      <Box
        sx={{
          display: "flex",
          flexDirection: "column",
          gap: "20px",
          boxSizing: "border-box",
          width: isBigScreen ? 390 : "auto",
          minHeight: isBigScreen ? undefined : "100%",
          padding: isBigScreen
            ? "32px 24px 0"
            : "calc(env(safe-area-inset-top) + 48px) 24px 0",
        }}
      >
        <Box
          sx={{
            marginTop: "auto",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: "14px",
            textAlign: "center",
          }}
        >
          <Box
            component="h2"
            id="streak-celebration-title"
            sx={{
              margin: 0,
              fontSize: 24,
              lineHeight: "30px",
              fontWeight: 600,
              letterSpacing: "-0.02em",
            }}
          >
            <StreakCountUp
              days={run.days}
              habit={
                overview.any_habit && !overview.any_habit.has_today
                  ? "open"
                  : "lit"
              }
            />{" "}
            {run.days === 1 ? "day into a new streak" : "days in a row"}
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
            {celebrated.score && <div>{scoreText(celebrated.score)}</div>}
          </Box>
        </Box>
        {isMilestone && data?.userStreakHistory && (
          <RunDays overview={overview} days={data.userStreakHistory.days} />
        )}
        <Box
          sx={{
            // Always in sight, even when the days don't fit on a small phone.
            position: "sticky",
            bottom: 0,
            marginTop: "auto",
            display: "flex",
            flexDirection: "column",
            gap: "10px",
            paddingTop: "12px",
            paddingBottom: isBigScreen
              ? "24px"
              : "calc(env(safe-area-inset-bottom) + 32px)",
            backgroundColor: strataColors.panel,
          }}
        >
          <Button variant="contained" size="large" onClick={close}>
            I&apos;m on it!
          </Button>
          {isMilestone && (
            <Button
              variant="outlined"
              size="large"
              component={Link}
              to={PAGE}
              onClick={close}
            >
              See streaks
            </Button>
          )}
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
