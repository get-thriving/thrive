import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/time_plans/routes/time-plans/questions/new";
import { renderRoute } from "#/core/testing/render";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/questions/new";
const FORM = { name: "What went well?", period: RecurringTaskPeriod.WEEKLY };

describe("the new time plan question page", () => {
  it("makes the question and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "timePlans.timePlanQuestionCreate",
      with: { name: "What went well?", period: RecurringTaskPeriod.WEEKLY },
      returns: { new_time_plan_question: { ref_id: "q" } },
      to: "/app/workspace/apps/time-plans/questions/q",
    });
  });

  it("comes back to make another", async () => {
    apiClient.timePlans.timePlanQuestionCreate.mockResolvedValue({
      new_time_plan_question: { ref_id: "q" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { ...FORM, intent: CREATE_AND_ANOTHER_INTENT }),
    );

    expect(locationOf(result)).toMatch(/questions\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanQuestionCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the page", () => {
  it("asks for the name and the period, a week to start with", async () => {
    renderRoute(page, { path: PATH });

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "",
    );
    expect(
      document.querySelector('input[name="period"]') as HTMLInputElement,
    ).toHaveValue(RecurringTaskPeriod.WEEKLY);
    expect(screen.getByRole("button", { name: "Create" })).toBeEnabled();
  });

  it("says so when it fails", async () => {
    renderRoute(page, {
      path: PATH,
      loader: () => {
        throw new Response("", { status: 500 });
      },
    });

    expect(
      await screen.findByText(
        "There was an error creating the time plan question! Please try again!",
      ),
    ).toBeTruthy();
  });
});
