import type { UserStreakOverview } from "@jupiter/webapi-client";
import { Difficulty, InboxTask } from "@jupiter/webapi-client";
import { z } from "zod";

const STREAK_RUN_SCHEMA = z.object({
  days: z.number(),
  start_date: z.string(),
  end_date: z.string(),
});

const USER_STREAK_SCHEMA = z.object({
  current_run: STREAK_RUN_SCHEMA.nullish(),
  last_run: STREAK_RUN_SCHEMA.nullish(),
  best_run: STREAK_RUN_SCHEMA.nullish(),
  has_today: z.boolean(),
});

/** What finishing something, or taking that back, did to the user's game. */
export const SCORE_ACTION_COOKIE_SCHEMA = z.object({
  score: z
    .object({
      latest_task_score: z.number(),
      has_lucky_puppy_bonus: z.boolean().nullable(),
      daily_total_score: z.number(),
      weekly_total_score: z.number(),
    })
    .nullable(),
  streak: z
    .object({
      has_new_any_task_day: z.boolean(),
      has_new_any_habit_day: z.boolean(),
      streak_overview: z.object({
        today: z.string(),
        any_task: USER_STREAK_SCHEMA,
        any_habit: USER_STREAK_SCHEMA.nullish(),
        vacation_until: z.string().nullish(),
      }),
    })
    .nullable(),
});

export type ScoreAction = z.infer<typeof SCORE_ACTION_COOKIE_SCHEMA>;

/** The streaks, if the action made the one of any task a day longer. */
export function newStreakDayOf(
  scoreAction: ScoreAction,
): UserStreakOverview | undefined {
  const streak = scoreAction.streak;
  return streak?.has_new_any_task_day ? streak.streak_overview : undefined;
}

/** What finishing something, or taking that back, did to the score. */
export function scoreText(score: NonNullable<ScoreAction["score"]>): string {
  const points = Math.abs(score.latest_task_score);
  const pointsText = points === 1 ? "1 point" : `${points} points`;
  const text =
    score.latest_task_score > 0
      ? `You scored ${pointsText}!`
      : `You lost ${pointsText}!`;
  return score.has_lucky_puppy_bonus
    ? `${text} You got a 🐶lucky puppy🐶 bonus!`
    : text;
}

export function estimateScoreForInboxTask(inboxTask: InboxTask): number {
  switch (inboxTask.difficulty) {
    case Difficulty.EASY:
      return 1 + (inboxTask.is_key ? 1 : 0);
    case Difficulty.MEDIUM:
      return 2 + (inboxTask.is_key ? 1 : 0);
    case Difficulty.HARD:
      return 5 + (inboxTask.is_key ? 1 : 0);
  }
}
