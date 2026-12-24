import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { renderWithProviders } from "#/core/testing/render";
import AddInboxTaskToPlans, {
  action,
  loader,
} from "#/core/apps/time_plans/routes/time-plans/add-inbox-task-to-plans";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/apps/time-plans/add-inbox-task-to-plans?inboxTaskRefId=5";

describe("the page that adds a task to time plans", () => {
  it("loads it, the time plans and the plans it is in already", async () => {
    apiClient.inboxTasks.inboxTaskLoad.mockResolvedValue({
      inbox_task: { ref_id: "5" },
    } as never);
    apiClient.timePlans.timePlanFind.mockResolvedValue({
      entries: [{ time_plan: { ref_id: "tp" } }],
    } as never);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ ref_id: "a" }],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      inboxTask: { ref_id: "5" },
      timePlans: [{ time_plan: { ref_id: "tp" } }],
      timePlanActivities: [{ ref_id: "a" }],
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith(
      expect.objectContaining({ target: "InboxTask:std:5" }),
    );
  });

  it("is not found for one that is not there", async () => {
    apiClient.inboxTasks.inboxTaskLoad.mockRejectedValue(makeApiError(404));
    apiClient.timePlans.timePlanFind.mockResolvedValue({
      entries: [],
    } as never);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [],
    } as never);

    await expect(loader(loaderArgs(PATH))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["tp1,tp2", ["tp1", "tp2"]],
    ["", []],
  ])("adds it to the plans %j and goes back to it", async (picked, refIds) => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: "add",
        targetTimePlanRefIds: picked,
        kind: TimePlanActivityKind.FINISH,
        feasability: TimePlanActivityFeasability.NICE_TO_HAVE,
      },
      calls: "timePlans.timePlanAssociateInboxTaskWithPlan",
      with: {
        inbox_task_ref_id: "5",
        time_plan_ref_ids: refIds,
        kind: TimePlanActivityKind.FINISH,
        feasability: TimePlanActivityFeasability.NICE_TO_HAVE,
      },
      to: "/app/workspace/core/inbox-tasks/5",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanAssociateInboxTaskWithPlan.mockRejectedValue(
      makeApiError(422, validationErrorBody("time_plan_ref_ids", "Too many")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          intent: "add",
          targetTimePlanRefIds: "tp1",
          kind: TimePlanActivityKind.FINISH,
          feasability: TimePlanActivityFeasability.MUST_DO,
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the page", () => {
  it("shows the plans to add it to, and goes back to it", async () => {
    renderWithProviders(<AddInboxTaskToPlans />, {
      path: PATH,
      loader: () => ({
        timePlans: [
          { time_plan: aTimePlan("1", { name: "This week" as never }) },
        ],
        timePlanActivities: [],
      }),
    });

    expect(await screen.findByText("Active Time Plans")).toBeTruthy();
    expect(screen.getAllByText("This week")).toHaveLength(2);
    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe("/app/workspace/core/inbox-tasks/5");
  });
});
