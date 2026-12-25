import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost } from "#/core/testing/route-cases";
import * as page from "#/core/apps/habits/routes/habits/habits/$id/streak-inactive-periods/reset";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/apps/habits/habits/1/streak-inactive-periods/reset";
const PARAMS = { id: "1" };

describe("the page that resets a habit's streak", () => {
  it("resets the streak and goes back to the habit", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { name: "Fresh start" },
      calls: "habits.habitStreakInactivePeriodReset",
      with: { habit_ref_id: "1", name: "Fresh start" },
      to: "/app/workspace/apps/habits/habits/1",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.habits.habitStreakInactivePeriodReset.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(actionArgs(PATH, { name: "Fresh start" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the reset streak page, shown", () => {
  it("posts the name of the break that resets the streak", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern:
        "/app/workspace/apps/habits/habits/:id/streak-inactive-periods/reset",
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Fresh start");
    await user.click(screen.getByRole("button", { name: "Reset Streak" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "reset", name: "Fresh start" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern:
      "/app/workspace/apps/habits/habits/:id/streak-inactive-periods/reset",
    error: "There was an error resetting the streak! Please try again!",
  });
});
