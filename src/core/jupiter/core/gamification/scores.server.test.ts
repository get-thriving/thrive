// @vitest-environment node
import type { RecordScoreResult } from "@jupiter/webapi-client";
import { createCookie } from "react-router";
import { describe, expect, it } from "vitest";

import { saveScoreAction } from "#/core/gamification/scores.server";
import { SCORE_ACTION_COOKIE_NAME } from "#/core/infra/names";

describe("saveScoreAction", () => {
  it("keeps the score just made for the next page to celebrate", async () => {
    const setCookie = await saveScoreAction({
      latest_task_score: 3,
      has_lucky_puppy_bonus: true,
      score_overview: {
        daily_score: { total_score: 10 },
        weekly_score: { total_score: 40 },
      },
    } as unknown as RecordScoreResult);

    expect(setCookie).toContain("Max-Age=3600");
    expect(setCookie).toContain("SameSite=Strict");
    expect(
      await createCookie(SCORE_ACTION_COOKIE_NAME).parse(
        setCookie.split(";")[0],
      ),
    ).toEqual({
      latest_task_score: 3,
      has_lucky_puppy_bonus: true,
      daily_total_score: 10,
      weekly_total_score: 40,
    });
  });
});
