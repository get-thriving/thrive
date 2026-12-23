import type { EntityId, JournalQuestion } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  JOURNAL_QUESTION_PERIOD_DISPLAY_ORDER,
  shiftQuestionDownInList,
  shiftQuestionUpInList,
  sortQuestionsByOrder,
} from "#/core/apps/journals/sub/question/root";

function question(refId: string): JournalQuestion {
  return { ref_id: refId as EntityId } as JournalQuestion;
}

const ORDER = ["a", "b", "c"] as EntityId[];

describe("journal questions", () => {
  it("sorts questions by the order, those it lacks last", () => {
    const questions = ["x", "c", "a", "y", "b"].map(question);

    expect(
      sortQuestionsByOrder(questions, ORDER).map((it) => it.ref_id),
    ).toEqual(["a", "b", "c", "x", "y"]);
  });

  it("moves a question up and down the order", () => {
    expect(shiftQuestionUpInList(question("b"), ORDER)).toEqual([
      "b",
      "a",
      "c",
    ]);
    expect(shiftQuestionDownInList(question("b"), ORDER)).toEqual([
      "a",
      "c",
      "b",
    ]);
    expect(ORDER).toEqual(["a", "b", "c"]);
  });

  it("leaves the order alone at its ends", () => {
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
    expect(JOURNAL_QUESTION_PERIOD_DISPLAY_ORDER[0]).toBe(
      RecurringTaskPeriod.YEARLY,
    );
    expect(JOURNAL_QUESTION_PERIOD_DISPLAY_ORDER[4]).toBe(
      RecurringTaskPeriod.DAILY,
    );
    expect(JOURNAL_QUESTION_PERIOD_DISPLAY_ORDER).toHaveLength(5);
  });
});
