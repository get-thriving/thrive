import type { UserStreakOverview } from "@jupiter/webapi-client";
import Cookies from "js-cookie";
import { useSnackbar } from "notistack";
import { useEffect, useState } from "react";

import {
  milestoneOf,
  SCORE_ACTION_COOKIE_SCHEMA,
  type ScoreAction,
} from "#/core/gamification/scores";
import { streakDays } from "#/core/gamification/streaks";
import { SCORE_ACTION_COOKIE_NAME } from "#/core/infra/names";
import { useBigScreen } from "#/core/infra/component/use-big-screen";

type Score = NonNullable<ScoreAction["score"]>;
type Streak = NonNullable<ScoreAction["streak"]>;

function formatStreakUpdate(streak: Streak): string | undefined {
  const { any_task: anyTask, any_habit: anyHabit } = streak.streak_overview;
  const habitDay =
    streak.has_new_any_habit_day && anyHabit
      ? `day ${streakDays(anyHabit)} with a habit`
      : undefined;
  if (streak.has_new_any_task_day) {
    const day = `🔥 Day ${streakDays(anyTask)}`;
    return habitDay ? `${day}, and ${habitDay}!` : `${day} of your streak!`;
  }
  return habitDay && `🔥 ${habitDay[0].toUpperCase()}${habitDay.slice(1)}!`;
}

function formatScoreUpdate(
  result: Score,
  opening: string,
  isBigScreen: boolean,
): string {
  let resultStr = "";

  const pointsStr =
    Math.abs(result.latest_task_score) === 1 ? "point" : "points";

  if (result.latest_task_score > 0) {
    resultStr += `${opening} You scored ${result.latest_task_score} ${pointsStr}!`;
  } else {
    resultStr += `😿 Snap! You lost ${Math.abs(
      result.latest_task_score,
    )} ${pointsStr}!`;
  }

  if (result.has_lucky_puppy_bonus) {
    resultStr += " You got a 🐶lucky puppy🐶 bonus! ";
  }

  if (isBigScreen) {
    resultStr += ` Which brings your total for today to ${result.daily_total_score} and for this week to ${result.weekly_total_score}.`;
  }

  return resultStr;
}

/** One message for both, or none if nothing is worth one. */
function formatScoreAction(
  scoreAction: ScoreAction,
  isBigScreen: boolean,
): string | undefined {
  const opening = scoreAction.streak
    ? formatStreakUpdate(scoreAction.streak)
    : undefined;
  return scoreAction.score
    ? formatScoreUpdate(scoreAction.score, opening ?? "⭐ Great!", isBigScreen)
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
    // A milestone is celebrated by `StreakMilestone`, over the page.
    if (scoreAction === undefined || milestoneOf(scoreAction)) {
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
