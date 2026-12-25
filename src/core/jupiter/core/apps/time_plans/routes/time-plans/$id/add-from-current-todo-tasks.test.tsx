import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  InboxTaskStatus,
  RecurringTaskPeriod,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { ASPECTS } from "#/core/apps/time_plans/testing/plan-world";
import { field } from "#/core/apps/time_plans/testing/task-picker-page";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { renderRoute } from "#/core/testing/render";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/add-from-current-todo-tasks";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PARAMS = { id: "tp" };
const PICK = {
  kind: TimePlanActivityKind.FINISH,
  feasability: TimePlanActivityFeasability.MUST_DO,
};

function withTimePlan(period = RecurringTaskPeriod.WEEKLY, extra = {}) {
  apiClient.timePlans.timePlanLoad.mockResolvedValue({
    time_plan: { ref_id: "tp", period },
    activities: [{ ref_id: "a" }],
    ...extra,
  } as never);
}

const PATH =
  "/app/workspace/apps/time-plans/tp/add-from-current-todo-tasks?time-plan%5Bview%5D=calendar";

describe("adding the current todos to a time plan", () => {
  it("loads the plan, the todos and the aspects", async () => {
    withSummaries([], { aspects: [{ ref_id: "1" }] });
    withTimePlan();
    apiClient.todo.todoTaskFind.mockResolvedValue({
      entries: [{ ref_id: "e" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      allAspects: [{ ref_id: "1" }],
      timePlan: { ref_id: "tp", period: RecurringTaskPeriod.WEEKLY },
      activities: [{ ref_id: "a" }],
      todoTasks: [{ ref_id: "e" }],
    });
  });

  it("is not found for a plan that is not there", async () => {
    withSummaries();
    apiClient.timePlans.timePlanLoad.mockRejectedValue(makeApiError(404));
    apiClient.todo.todoTaskFind.mockResolvedValue({ entries: [] } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["add", false],
    ["add-and-override", true],
  ])("does %s, overriding the dates: %s", async (intent, override) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent, targetTodoTaskRefIds: "x,y", ...PICK },
      calls: "timePlans.timePlanAssociateWithTodoTasks",
      with: {
        ref_id: "tp",
        todo_task_ref_ids: ["x", "y"],
        override_existing_dates: override,
        ...PICK,
      },
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("adds none when none are picked", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "add", targetTodoTaskRefIds: "", ...PICK },
      calls: "timePlans.timePlanAssociateWithTodoTasks",
      with: expect.objectContaining({ todo_task_ref_ids: [] }),
      to: "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    });
  });

  it("loads no aspects without the life plan", async () => {
    withSummaries([], { aspects: null });
    withTimePlan();
    apiClient.todo.todoTaskFind.mockResolvedValue({ entries: [] } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      allAspects: undefined,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateWithTodoTasks.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not allowed")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "add", targetTodoTaskRefIds: "x", ...PICK },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

// Call the bank is of Work, Book a doctor of Health; Pay the rent is done,
// Old news archived, Lost has no task, and File taxes is in the plan.
function anEntry(
  refId: string,
  name: string,
  aspectRefId: string,
  inboxTask: Partial<ReturnType<typeof anInboxTask>> | null = {},
) {
  return {
    todo_task: aTodoTask(refId, {
      name: name as never,
      aspect_ref_id: aspectRefId as never,
    }),
    inbox_task: inboxTask === null ? null : anInboxTask(`i${refId}`, inboxTask),
    aspect: ASPECTS.find((aspect) => aspect.ref_id === aspectRefId) ?? null,
  };
}

const TODOS = [
  anEntry("1", "Call the bank", "3"),
  anEntry("2", "Book a doctor", "2", { status: InboxTaskStatus.IN_PROGRESS }),
  anEntry("3", "Pay the rent", "3", { status: InboxTaskStatus.DONE }),
  anEntry("4", "Old news", "3", { archived: true }),
  anEntry("5", "Lost", "3", null),
  anEntry("6", "File taxes", "3"),
  anEntry("7", "Nowhere", "9"),
];

function show(options: { archived?: boolean; lifePlan?: boolean } = {}) {
  return renderRoute(page, {
    path: PATH,
    pattern: "/app/workspace/apps/time-plans/:id/add-from-current-todo-tasks",
    loaderData: {
      allAspects: options.lifePlan === false ? undefined : ASPECTS,
      timePlan: aTimePlan("tp", { archived: options.archived ?? false }),
      activities: [anActivity("a", "TodoTask:std:6")],
      todoTasks: TODOS,
    },
  });
}

describe("the page", () => {
  it("lists the todos to work on, by aspect", async () => {
    show();

    expect(await screen.findByText("Call the bank")).toBeTruthy();
    expect(screen.getByText("Book a doctor")).toBeTruthy();
    expect(screen.getByText("In Progress")).toBeTruthy();
    expect(screen.getByText("Life / Work")).toBeTruthy();
    expect(screen.getByText("Life / Health")).toBeTruthy();
    for (const name of [
      "Pay the rent",
      "Old news",
      "Lost",
      "File taxes",
      "Nowhere",
    ]) {
      expect(screen.queryByText(name)).toBeNull();
    }
  });

  it("lists them all together without the life plan", async () => {
    show({ lifePlan: false });

    expect(await screen.findByText("All Todos")).toBeTruthy();
    expect(screen.getByText("Call the bank")).toBeTruthy();
    expect(screen.getByText("Nowhere")).toBeTruthy();
  });

  it("picks the todos to add, and unpicks them", async () => {
    const { user } = show();

    await user.click(await screen.findByText("Call the bank"));
    await user.click(screen.getByText("Book a doctor"));
    expect(field("targetTodoTaskRefIds")).toHaveValue("1,2");
    await user.click(screen.getByText("Call the bank"));
    expect(field("targetTodoTaskRefIds")).toHaveValue("2");
  });

  it("adds them as nice to haves to finish, and goes back to the plan", async () => {
    show();

    expect(await screen.findByRole("button", { name: "Add" })).toBeEnabled();
    expect(
      screen.getByRole("button", { name: "Add And Override Dates" }),
    ).toBeEnabled();
    expect(field("kind")).toHaveValue(TimePlanActivityKind.FINISH);
    expect(field("feasability")).toHaveValue(
      TimePlanActivityFeasability.NICE_TO_HAVE,
    );
    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar");
  });

  it("changes nothing in an archived plan", async () => {
    show({ archived: true });

    expect(await screen.findByRole("button", { name: "Add" })).toBeDisabled();
  });

  it.each([
    [404, "Could not find time plan #tp!"],
    [500, "There was an error loading time plan #tp! Please try again!"],
  ])("says so when the plan fails with %i", async (status, message) => {
    renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/time-plans/:id/add-from-current-todo-tasks",
      loader: () => {
        throw new Response("", { status });
      },
    });

    expect(await screen.findByText(message)).toBeTruthy();
  });
});
