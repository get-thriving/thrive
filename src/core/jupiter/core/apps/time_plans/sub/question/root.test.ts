import type { EntityId, TimePlanQuestion } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  shiftQuestionDownInList,
  shiftQuestionUpInList,
  sortQuestionsByOrder,
  TIME_PLAN_QUESTION_PERIOD_DISPLAY_ORDER,
} from "#/core/apps/time_plans/sub/question/root";

function question(refId: string): TimePlanQuestion {
  return { ref_id: refId as EntityId } as TimePlanQuestion;
}

const ORDER = ["a", "b", "c"] as EntityId[];

describe("time plan questions", () => {
  it("sorts questions by the order, those it lacks last", () => {
    expect(
      sortQuestionsByOrder(["x", "c", "a", "b"].map(question), ORDER).map(
        (it) => it.ref_id,
      ),
    ).toEqual(["a", "b", "c", "x"]);
  });

  it("moves a question up and down, not past the ends", () => {
    expect(shiftQuestionUpInList(question("c"), ORDER)).toEqual([
      "a",
      "c",
      "b",
    ]);
    expect(shiftQuestionDownInList(question("a"), ORDER)).toEqual([
      "b",
      "a",
      "c",
    ]);
    expect(shiftQuestionUpInList(question("a"), ORDER)).toBe(ORDER);
    expect(shiftQuestionDownInList(question("c"), ORDER)).toBe(ORDER);
  });

  it("refuses to move a question that is not in the order", () => {
    expect(() => shiftQuestionUpInList(question("x"), ORDER)).toThrow(
      "Invariant violation",
    );
    expect(() => shiftQuestionDownInList(question("x"), ORDER)).toThrow(
      "Invariant violation",
    );
  });

  it("shows the longest periods first", () => {
    expect(TIME_PLAN_QUESTION_PERIOD_DISPLAY_ORDER).toEqual([
      RecurringTaskPeriod.YEARLY,
      RecurringTaskPeriod.QUARTERLY,
      RecurringTaskPeriod.MONTHLY,
      RecurringTaskPeriod.WEEKLY,
      RecurringTaskPeriod.DAILY,
    ]);
  });
});
