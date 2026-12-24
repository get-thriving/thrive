import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import * as page from "#/core/apps/time_plans/routes/time-plans/questions";
import { renderRoute } from "#/core/testing/render";
import { makeIntent } from "#/core/infra/intent";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/questions";

describe("the time plan questions page", () => {
  it("loads the questions in their order", async () => {
    apiClient.timePlans.timePlanQuestionFind.mockResolvedValue({
      questions: [{ ref_id: "q" }],
      order_of_questions: { [RecurringTaskPeriod.WEEKLY]: ["q"] },
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      questions: [{ ref_id: "q" }],
      orderOfQuestions: { [RecurringTaskPeriod.WEEKLY]: ["q"] },
    });
  });

  it("puts a period's questions in a new order", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        intent: makeIntent("reorder", {
          period: RecurringTaskPeriod.WEEKLY,
          newOrderOfQuestions: ["q2", "q1"],
        }),
      },
      calls: "timePlans.timePlanQuestionReorder",
      with: {
        period: RecurringTaskPeriod.WEEKLY,
        order_of_questions: ["q2", "q1"],
      },
      to: PATH,
    });
  });

  it("does not reorder without the period", async () => {
    await expect(
      page.action(
        actionArgs(PATH, {
          intent: makeIntent("reorder", { newOrderOfQuestions: ["q"] }),
        }),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("does nothing it does not know", async () => {
    await expect(
      page.action(actionArgs(PATH, { intent: "shuffle" })),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("does not reorder without the order", async () => {
    await expect(
      page.action(
        actionArgs(PATH, {
          intent: makeIntent("reorder", { period: RecurringTaskPeriod.WEEKLY }),
        }),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });
});

function aQuestion(refId: string, name: string, period: RecurringTaskPeriod) {
  return {
    ref_id: refId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z",
    last_modified_time: "2026-06-01T09:00:00Z",
    name,
    time_plan_domain_ref_id: "1",
    period,
  };
}

// Two questions of a week, asked 2 then 1, and one of a month, in no order.
const LOADED = {
  questions: [
    aQuestion("3", "What is the theme?", RecurringTaskPeriod.MONTHLY),
    aQuestion("1", "What went well?", RecurringTaskPeriod.WEEKLY),
    aQuestion("2", "What is first?", RecurringTaskPeriod.WEEKLY),
  ],
  orderOfQuestions: { [RecurringTaskPeriod.WEEKLY]: ["2", "1"] },
};

describe("the page", () => {
  it("lists the questions by period, the longest first, in their order", async () => {
    renderRoute(page, { path: PATH, loaderData: LOADED });

    expect(await screen.findByText("Weekly Questions")).toBeTruthy();
    expect(screen.getByText("Monthly Questions")).toBeTruthy();
    expect(
      screen.getAllByText(/^What/u).map((question) => question.textContent),
    ).toEqual(["What is the theme?", "What is first?", "What went well?"]);
    expect(
      screen.getByRole("link", { name: "What went well?" }),
    ).toHaveAttribute("href", `${PATH}/1`);
  });

  it("moves a question up", async () => {
    const reorder = vi.fn(async ({ request }: { request: Request }) => {
      return (await request.formData()).get("intent");
    });
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: LOADED,
      action: reorder,
    });

    await screen.findByText("Weekly Questions");
    await user.click(
      document.getElementById("time-plan-question-1-up") as HTMLElement,
    );
    await vi.waitFor(() => expect(reorder).toHaveBeenCalled());
    expect(await reorder.mock.results[0].value).toBe(
      makeIntent("reorder", {
        period: RecurringTaskPeriod.WEEKLY,
        newOrderOfQuestions: ["1", "2"],
      }),
    );
  });

  it("says where to start without questions", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: { questions: [], orderOfQuestions: {} },
    });

    expect(await screen.findByText("You Have To Start Somewhere")).toBeTruthy();
  });

  it("says so when the questions are not there", async () => {
    renderRoute(page, {
      path: PATH,
      loader: () => {
        throw new Response("", { status: 404 });
      },
    });

    expect(
      await screen.findByText("Could not find the time plan questions!"),
    ).toBeTruthy();
  });

  it("says so when the questions fail to load", async () => {
    renderRoute(page, {
      path: PATH,
      loader: () => {
        throw new Response("", { status: 500 });
      },
    });

    expect(
      await screen.findByText(
        "There was an error loading the time plan questions! Please try again!",
      ),
    ).toBeTruthy();
  });
});
