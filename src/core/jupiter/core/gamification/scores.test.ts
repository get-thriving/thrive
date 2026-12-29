import { Difficulty } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  estimateScoreForInboxTask,
  milestoneOf,
  SCORE_ACTION_COOKIE_SCHEMA,
} from "#/core/gamification/scores";
import { aStreak, aStreakOverview } from "#/core/gamification/testing/streak";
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

  it("finds a milestone only when the day that makes it is new", () => {
    const reached = (days: number, isNew: boolean) =>
      milestoneOf({
        score: null,
        streak: {
          has_new_any_task_day: isNew,
          has_new_any_habit_day: true,
          streak_overview: aStreakOverview({ any_task: aStreak(days) }),
        },
      });

    expect(reached(30, true)?.any_task.current_run?.days).toBe(30);
    expect(reached(30, false)).toBeUndefined();
    expect(reached(31, true)).toBeUndefined();
    expect(milestoneOf({ score: null, streak: null })).toBeUndefined();
  });
});
