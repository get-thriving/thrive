import type { UserStreakOverview } from "@jupiter/webapi-client";
import SportsEsportsIcon from "@mui/icons-material/SportsEsports";
import { Box } from "@mui/material";
import { useAnimate } from "framer-motion";
import { useContext, useEffect } from "react";
import { Link } from "react-router";

import { StreakFlame } from "#/core/gamification/component/streak-flame";
import type { ScoreAction } from "#/core/gamification/scores";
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
  todayScore: number;
  /** The last thing that changed what it shows, which makes it bounce. */
  scoreAction?: ScoreAction;
  /** On a phone it has no outline, and is as tall as a finger needs. */
  phone?: boolean;
}

/**
 * The streak and today's score in the top bar, which lead to the page about
 * them.
 */
export function StreakChip({ scoreAction, ...props }: StreakChipProps) {
  const [chipRef, animateChip] = useAnimate();
  const { today } = useContext(TopLevelInfoContext);
  const overview = streakOverviewOn(props.overview, today);
  const { any_task: anyTask, any_habit: anyHabit } = overview;
  const days = streakDays(anyTask);
  const streakText = anyHabit
    ? `${daysText(days)}, ${streakDays(anyHabit)} with a habit`
    : daysText(days);
  const iconSize = props.phone ? 20 : 18;

  useEffect(() => {
    if (!scoreAction) return;
    animateChip(chipRef.current, { scale: 1.2 }, { duration: 0.15 }).then(
      () => {
        animateChip(chipRef.current, { scale: 1 }, { duration: 0.15 });
      },
    );
  }, [animateChip, chipRef, scoreAction]);

  return (
    <Box
      ref={chipRef}
      id="streak-chip"
      component={Link}
      to="/app/workspace/gamification"
      aria-label={`Streak: ${streakText}. Score today: ${props.todayScore}`}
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
        size={iconSize}
        task={streakLayerState(anyTask, overview)}
        habit={streakLayerState(anyHabit ?? anyTask, overview)}
      />
      <span>{days}</span>
      <SportsEsportsIcon
        sx={{
          marginLeft: "4px",
          fontSize: iconSize,
          color: strataColors.textMuted,
        }}
      />
      <span>{props.todayScore}</span>
    </Box>
  );
}
