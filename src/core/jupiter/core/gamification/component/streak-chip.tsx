import type { UserStreakOverview } from "@jupiter/webapi-client";
import { Box } from "@mui/material";
import { useContext } from "react";
import { Link } from "react-router";

import { StreakFlame } from "#/core/gamification/component/streak-flame";
import {
  daysText,
  streakDays,
  streakLayerState,
  streakOverviewOn,
} from "#/core/gamification/streaks";
import { strataColors } from "#/core/infra/component/strata-tokens";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

interface StreakChipProps {
  overview: UserStreakOverview;
  /** On a phone it has no outline, and is as tall as a finger needs. */
  phone?: boolean;
}

/** The streak in the top bar, which leads to the page about it. */
export function StreakChip(props: StreakChipProps) {
  const { today } = useContext(TopLevelInfoContext);
  const overview = streakOverviewOn(props.overview, today);
  const { any_task: anyTask, any_habit: anyHabit } = overview;
  const days = streakDays(anyTask);
  return (
    <Box
      id="streak-chip"
      component={Link}
      to="/app/workspace/gamification"
      aria-label={
        anyHabit
          ? `Streak: ${daysText(days)}, ${streakDays(anyHabit)} with a habit`
          : `Streak: ${daysText(days)}`
      }
      sx={{
        display: "flex",
        alignItems: "center",
        gap: "6px",
        height: props.phone ? 44 : 30,
        padding: "0 8px",
        margin: "0 4px",
        border: props.phone ? "none" : `1px solid ${strataColors.lineStrong}`,
        borderRadius: "4px",
        textDecoration: "none",
        fontSize: props.phone ? 15 : 13,
        fontWeight: 600,
        fontVariantNumeric: "tabular-nums",
        color: strataColors.text,
      }}
    >
      <StreakFlame
        size={props.phone ? 20 : 18}
        task={streakLayerState(anyTask, overview)}
        habit={streakLayerState(anyHabit ?? anyTask, overview)}
      />
      {days}
    </Box>
  );
}
