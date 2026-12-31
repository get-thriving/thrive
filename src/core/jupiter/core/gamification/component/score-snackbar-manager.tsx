import type { UserStreakOverview } from "@jupiter/webapi-client";
import Cookies from "js-cookie";
import { useSnackbar } from "notistack";
import { useEffect, useState } from "react";

import {
  newStreakDayOf,
  SCORE_ACTION_COOKIE_SCHEMA,
  type ScoreAction,
  scoreText,
} from "#/core/gamification/scores";
import { streakDays } from "#/core/gamification/streaks";
import { SCORE_ACTION_COOKIE_NAME } from "#/core/infra/names";
import { useBigScreen } from "#/core/infra/component/use-big-screen";

type Score = NonNullable<ScoreAction["score"]>;

function formatScoreUpdate(
  score: Score,
  opening: string,
  isBigScreen: boolean,
): string {
  const text = `${score.latest_task_score > 0 ? opening : "😿 Snap!"} ${scoreText(score)}`;
  return isBigScreen
    ? `${text} Which brings your total for today to ${score.daily_total_score} and for this week to ${score.weekly_total_score}.`
    : text;
}

/** One message for both, or none if nothing is worth one. */
function formatScoreAction(
  { score, streak }: ScoreAction,
  isBigScreen: boolean,
): string | undefined {
  const opening = streak?.has_new_any_habit_day
    ? `🔥 Day ${streakDays(streak.streak_overview.any_habit!)} with a habit!`
    : undefined;
  return score
    ? formatScoreUpdate(score, opening ?? "⭐ Great!", isBigScreen)
    : opening;
}

/** The last action that changed the scores or the streaks, and each of them. */
export interface LatestScoreAction {
  scoreAction?: ScoreAction;
  // An action does not have to change both, so these can be of earlier ones.
  score?: Score;
  streakOverview?: UserStreakOverview;
}

export function useScoreActionSingleton(): LatestScoreAction {
  const [latest, setLatest] = useState<LatestScoreAction>({});

  useEffect(() => {
    const interval = setInterval(() => {
      const scoreActionStr = Cookies.get(SCORE_ACTION_COOKIE_NAME);
      if (scoreActionStr === undefined) {
        return;
      }
      // First, so that one that can't be read is not tried again and again.
      Cookies.remove(SCORE_ACTION_COOKIE_NAME);
      const scoreAction = SCORE_ACTION_COOKIE_SCHEMA.safeParse(
        JSON.parse(atob(scoreActionStr)),
      ).data;
      if (scoreAction === undefined) {
        return;
      }
      setLatest((before) => ({
        scoreAction,
        score: scoreAction.score ?? before.score,
        streakOverview:
          scoreAction.streak?.streak_overview ?? before.streakOverview,
      }));
    }, 100);

    return () => clearInterval(interval);
  }, []);

  return latest;
}

interface ScoreSnackbarManagerProps {
  scoreAction: ScoreAction | undefined;
}

export function ScoreSnackbarManager({
  scoreAction,
}: ScoreSnackbarManagerProps) {
  const { enqueueSnackbar } = useSnackbar();
  const isBigScreen = useBigScreen();

  useEffect(() => {
    // A new day of the streak is for `StreakCelebration`, over the page.
    if (scoreAction === undefined || newStreakDayOf(scoreAction)) {
      return;
    }
    const message = formatScoreAction(scoreAction, isBigScreen);
    if (message !== undefined) {
      enqueueSnackbar(message, {
        key: "gamification",
        autoHideDuration: 3000,
        hideIconVariant: true,
        variant:
          scoreAction.score && scoreAction.score.latest_task_score <= 0
            ? "warning"
            : "success",
      });
    }
  }, [enqueueSnackbar, isBigScreen, scoreAction]);

  return null;
}
