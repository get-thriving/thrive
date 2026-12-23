import { Difficulty } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  estimateScoreForInboxTask,
  SCORE_ACTION_COOKIE_SCHEMA,
} from "#/core/gamification/scores";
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
    const action = {
      latest_task_score: 2,
      has_lucky_puppy_bonus: null,
      daily_total_score: 10,
      weekly_total_score: 40,
    };

    expect(SCORE_ACTION_COOKIE_SCHEMA.parse(action)).toEqual(action);
    expect(
      SCORE_ACTION_COOKIE_SCHEMA.safeParse({
        ...action,
        daily_total_score: "a",
      }).success,
    ).toBe(false);
  });
});
