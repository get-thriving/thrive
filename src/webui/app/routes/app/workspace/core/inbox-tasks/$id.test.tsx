// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  locationOf,
  withSummaries,
} from "@jupiter/core/testing/route-cases";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { aScoreOverview } from "@jupiter/core/gamification/testing/score";

import { action, loader } from "~/routes/app/workspace/core/inbox-tasks/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/inbox-tasks/t";
const PARAMS = { id: "t" };
const LIST = "/app/workspace/core/inbox-tasks";
const FIELDS = {
  namespace: "TodoTask:std",
  name: "Water the plants",
  status: InboxTaskStatus.NOT_STARTED,
  isKey: "on",
  eisen: Eisen.URGENT,
  difficulty: Difficulty.EASY,
  actionableDate: "2026-06-10",
  dueDate: "2026-06-13",
};

describe("the inbox task page's loader", () => {
  it("loads the task and the time plans it is in", async () => {
    withSummaries();
    apiClient.inboxTasks.inboxTaskLoad.mockResolvedValue({
      inbox_task: { ref_id: "t" },
    } as never);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ time_plan: { ref_id: "tp" } }],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      info: { inbox_task: { ref_id: "t" } },
      timePlanEntries: [{ time_plan: { ref_id: "tp" } }],
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith({
      allow_archived: true,
      target: "InboxTask:std:t",
    });
  });

  it("leaves the time plans out when they are off", async () => {
    withSummaries([WorkspaceFeature.TIME_PLANS]);
    apiClient.inboxTasks.inboxTaskLoad.mockResolvedValue({
      inbox_task: { ref_id: "t" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      timePlanEntries: undefined,
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).not.toHaveBeenCalled();
  });

  it("is not found for a task that is not there", async () => {
    withSummaries();
    apiClient.inboxTasks.inboxTaskLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the inbox task page's action", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("saves every field of a task one made, and goes back to the inbox", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", ...FIELDS },
      calls: "inboxTasks.inboxTaskUpdate",
      with: {
        ref_id: "t",
        name: { should_change: true, value: "Water the plants" },
        status: { should_change: true, value: InboxTaskStatus.NOT_STARTED },
        is_key: { should_change: true, value: true },
        eisen: { should_change: true, value: Eisen.URGENT },
        difficulty: { should_change: true, value: Difficulty.EASY },
        actionable_date: { should_change: true, value: "2026-06-10" },
        due_date: { should_change: true, value: "2026-06-13" },
      },
      to: LIST,
    });
  });

  it("changes only the status and the dates of a generated task", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        ...FIELDS,
        namespace: "Habit:std",
        actionableDate: "",
        dueDate: "",
      },
      calls: "inboxTasks.inboxTaskUpdate",
      with: {
        ref_id: "t",
        name: { should_change: false },
        status: { should_change: true, value: InboxTaskStatus.NOT_STARTED },
        is_key: { should_change: false },
        eisen: { should_change: false },
        difficulty: { should_change: false },
        actionable_date: { should_change: true, value: undefined },
        due_date: { should_change: true, value: undefined },
      },
      to: LIST,
    });
  });

  it.each([
    ["mark-done", InboxTaskStatus.DONE],
    ["mark-not-done", InboxTaskStatus.NOT_DONE],
    ["start", InboxTaskStatus.IN_PROGRESS],
    ["restart", InboxTaskStatus.IN_PROGRESS],
    ["block", InboxTaskStatus.BLOCKED],
    ["stop", InboxTaskStatus.NOT_STARTED],
    ["reactivate", InboxTaskStatus.NOT_STARTED],
  ])("does %s by moving the task to %s", async (intent, status) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { ...FIELDS, intent },
      calls: "inboxTasks.inboxTaskUpdate",
      with: expect.objectContaining({
        status: { should_change: true, value: status },
      }),
      to: LIST,
    });
  });

  it("hands the score a done task earned to the inbox in a cookie", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue({
      record_score_result: {
        latest_task_score: 2,
        has_lucky_puppy_bonus: false,
        score_overview: aScoreOverview(),
      },
    } as never);

    const result = await action(
      actionArgs(PATH, { ...FIELDS, intent: "mark-done" }, PARAMS),
    );

    expect(locationOf(result)).toBe(LIST);
    expect((result as Response).headers.get("Set-Cookie")).toMatch(/score/iu);
  });

  it.each([
    ["delay-1-day", "2026-06-16", "2026-06-19"],
    ["delay-1-week", "2026-06-22", "2026-06-25"],
    ["delay-1-month", "2026-07-15", "2026-07-18"],
  ])(
    "does %s from today, keeping the days between the dates",
    async (intent, actionable, due) => {
      vi.useFakeTimers({ toFake: ["Date"] });
      vi.setSystemTime(new Date(2026, 5, 15, 12));

      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { ...FIELDS, intent },
        calls: "inboxTasks.inboxTaskUpdate",
        with: {
          ref_id: "t",
          name: { should_change: false },
          status: { should_change: false },
          is_key: { should_change: false },
          eisen: { should_change: false },
          difficulty: { should_change: false },
          actionable_date: { should_change: true, value: actionable },
          due_date: { should_change: true, value: due },
        },
        to: LIST,
      });
    },
  );

  it.each([
    ["only a due date", { actionableDate: "" }, "2026-06-16"],
    ["no due date", { dueDate: "" }, undefined],
  ])("delays a task with %s", async (_, dates, due) => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 5, 15, 12));

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { ...FIELDS, ...dates, intent: "delay-1-day" },
      calls: "inboxTasks.inboxTaskUpdate",
      with: expect.objectContaining({
        actionable_date: { should_change: true, value: "2026-06-16" },
        due_date: { should_change: true, value: due },
      }),
      to: LIST,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the inbox",
    async (intent, verb) => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `inboxTasks.inboxTask${verb}`,
        with: { ref_id: "t" },
        to: LIST,
      });
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await action(actionArgs(PATH, { ...FIELDS, intent: "update" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
