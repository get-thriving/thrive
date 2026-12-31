import { Difficulty } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  estimateScoreForInboxTask,
  newStreakDayOf,
  SCORE_ACTION_COOKIE_SCHEMA,
  scoreText,
} from "#/core/gamification/scores";
import { aStreakOverview } from "#/core/gamification/testing/streak";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

describe("scores", () => {
  it("scores a task by its difficulty, one more if it is key", () => {
    const score = (difficulty: Difficulty, isKey: boolean) =>
      estimateScoreForInboxTask(
        anInboxTask("1", { difficulty, is_key: isKey }),
      );

    expect(score(Difficulty.EASY, false)).toBe(1);
    expect(score(Difficulty.MEDIUM, false)).toBe(2);
    expect(score(Difficulty.HARD, false)).toBe(5);
    expect(score(Difficulty.EASY, true)).toBe(2);
    expect(score(Difficulty.HARD, true)).toBe(6);
  });

  it("reads a score action out of its cookie, and nothing else", () => {
    const score = {
      latest_task_score: 2,
      has_lucky_puppy_bonus: null,
      daily_total_score: 10,
      weekly_total_score: 40,
    };
    const streak = {
      has_new_any_task_day: true,
      has_new_any_habit_day: false,
      streak_overview: aStreakOverview({ any_habit: null }),
    };

    for (const action of [
      { score, streak },
      { score, streak: null },
      { score: null, streak },
    ]) {
      expect(SCORE_ACTION_COOKIE_SCHEMA.parse(action)).toEqual(action);
    }
    expect(
      SCORE_ACTION_COOKIE_SCHEMA.safeParse({
        score: { ...score, daily_total_score: "a" },
        streak: null,
      }).success,
    ).toBe(false);
  });

  it("finds the streaks only when the day is new for the one of any task", () => {
    const recorded = (isNew: boolean) =>
      newStreakDayOf({
        score: null,
        streak: {
          has_new_any_task_day: isNew,
          has_new_any_habit_day: true,
          streak_overview: aStreakOverview(),
        },
      });

    expect(recorded(true)).toEqual(aStreakOverview());
    expect(recorded(false)).toBeUndefined();
    expect(newStreakDayOf({ score: null, streak: null })).toBeUndefined();
  });

  it("says what an action did to the score", () => {
    const text = (points: number, isLucky = false) =>
      scoreText({
        latest_task_score: points,
        has_lucky_puppy_bonus: isLucky,
        daily_total_score: 10,
        weekly_total_score: 40,
      });

    expect(text(1)).toBe("You scored 1 point!");
    expect(text(-2)).toBe("You lost 2 points!");
    expect(text(5, true)).toBe(
      "You scored 5 points! You got a 🐶lucky puppy🐶 bonus!",
    );
  });
});
