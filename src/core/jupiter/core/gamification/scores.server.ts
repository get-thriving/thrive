import type {
  RecordScoreResult,
  RecordStreakResult,
} from "@jupiter/webapi-client";
import { createCookie } from "react-router";

import type { ScoreAction } from "#/core/gamification/scores";
import { SCORE_ACTION_COOKIE_NAME } from "#/core/infra/names";

const scoreActionCookie = createCookie(SCORE_ACTION_COOKIE_NAME, {
  maxAge: 60 * 60, // 1 hour
  path: "/",
  sameSite: "strict",
});

/** Keep what an action did to the scores and the streaks, for the page to show. */
export async function saveScoreAction(
  score: RecordScoreResult | null | undefined,
  streak?: RecordStreakResult | null,
) {
  const scoreAction: ScoreAction = {
    score: score
      ? {
          latest_task_score: score.latest_task_score,
          has_lucky_puppy_bonus: score.has_lucky_puppy_bonus ?? null,
          daily_total_score: score.score_overview.daily_score.total_score,
          weekly_total_score: score.score_overview.weekly_score.total_score,
        }
      : null,
    streak: streak ?? null,
  };
  return await scoreActionCookie.serialize(scoreAction);
}
