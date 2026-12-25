import type { EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  QUESTION_PERIOD_DISPLAY_ORDER,
  sortQuestionsByOrder,
} from "#/core/common/question-order";

function question(refId: string) {
  return { ref_id: refId as EntityId };
}

describe("sortQuestionsByOrder", () => {
  it("sorts questions by the order, those it lacks last as they were", () => {
    const questions = ["x", "c", "a", "y", "b"].map(question);

    expect(
      sortQuestionsByOrder(questions, ["a", "b", "c"] as EntityId[]).map(
        (it) => it.ref_id,
      ),
    ).toEqual(["a", "b", "c", "x", "y"]);
    expect(questions.map((it) => it.ref_id)).toEqual(["x", "c", "a", "y", "b"]);
  });
});

describe("QUESTION_PERIOD_DISPLAY_ORDER", () => {
  it("goes from the longest period to the shortest", () => {
    expect(QUESTION_PERIOD_DISPLAY_ORDER).toEqual([
      RecurringTaskPeriod.YEARLY,
      RecurringTaskPeriod.QUARTERLY,
      RecurringTaskPeriod.MONTHLY,
      RecurringTaskPeriod.WEEKLY,
      RecurringTaskPeriod.DAILY,
    ]);
  });
});
