// @vitest-environment node
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { action, loader } from "#/core/apps/todo/routes/todos/$id";
import { aScoreOverview } from "#/core/gamification/testing/score";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { PUBLISH_INTENTS, locationOf } from "#/core/testing/route-cases";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/todos/4";
const PARAMS = { id: "4" };

const FIELDS = {
  name: "Write the report",
  status: InboxTaskStatus.NOT_STARTED,
  eisen: Eisen.IMPORTANT,
  difficulty: Difficulty.MEDIUM,
  actionableDate: "",
  dueDate: "",
};

function updateArgs() {
  return apiClient.todo.todoTaskUpdate.mock.calls[0][0];
}

describe("the todo page's loader", () => {
  function summariesWith(closed: WorkspaceFeature[]) {
    apiClient.application.getSummaries.mockResolvedValue({
      workspace: aWorkspace(closed),
      life_plan: null,
      aspects: [],
      chapters: [],
      goals: [],
      milestones: [],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.contacts.contactFind.mockResolvedValue({
      contacts: [],
    } as never);
    apiClient.todo.todoTaskLoad.mockResolvedValue({
      todo_task: { ref_id: "4" },
      contacts: [],
      inbox_task: { ref_id: "40" },
      time_event_blocks: [],
    } as never);
  }

  it("loads the todo and the time plan activities that plan it", async () => {
    summariesWith([]);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ time_plan_activity: { ref_id: "7" } }],
    } as never);

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(apiClient.todo.todoTaskLoad).toHaveBeenCalledWith({
      ref_id: "4",
      allow_archived: true,
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith({ allow_archived: true, target: "TodoTask:std:4" });
    expect(data).toMatchObject({
      todoTask: { ref_id: "4" },
      tags: [],
      contacts: [],
      location: null,
      accessStatus: null,
      timePlanActivities: [{ time_plan_activity: { ref_id: "7" } }],
    });
  });

  it("asks for no time plans when the workspace has none", async () => {
    summariesWith([WorkspaceFeature.TIME_PLANS]);

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).not.toHaveBeenCalled();
    expect(data?.timePlanActivities).toBeUndefined();
  });

  it("is not found for a todo that is not there", async () => {
    summariesWith([]);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [],
    } as never);
    apiClient.todo.todoTaskLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the todo page's action", () => {
  beforeEach(() => {
    apiClient.todo.todoTaskUpdate.mockResolvedValue({} as never);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("keeps the score earned, to show it", async () => {
    apiClient.todo.todoTaskUpdate.mockResolvedValue({
      record_score_result: {
        latest_task_score: 2,
        has_lucky_puppy_bonus: false,
        score_overview: aScoreOverview(),
      },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: "mark-done", ...FIELDS }, PARAMS),
    );

    expect(locationOf(result)).toBe("/app/workspace/apps/todos");
    expect((result as Response).headers.get("Set-Cookie")).toBeTruthy();
  });

  it.each([
    ["mark-done", InboxTaskStatus.DONE],
    ["mark-not-done", InboxTaskStatus.NOT_DONE],
    ["start", InboxTaskStatus.IN_PROGRESS],
    ["restart", InboxTaskStatus.IN_PROGRESS],
    ["block", InboxTaskStatus.BLOCKED],
    ["stop", InboxTaskStatus.NOT_STARTED],
    ["reactivate", InboxTaskStatus.NOT_STARTED],
    ["update", InboxTaskStatus.NOT_STARTED],
  ])("%s sets the status to %s", async (intent, status) => {
    const result = await action(
      actionArgs(PATH, { intent, ...FIELDS }, PARAMS),
    );

    expect(updateArgs()).toMatchObject({
      ref_id: "4",
      name: { should_change: true, value: "Write the report" },
      status: { should_change: true, value: status },
      is_key: { should_change: true, value: false },
      aspect_ref_id: { should_change: false },
      actionable_date: { should_change: true, value: null },
      due_date: { should_change: true, value: null },
    });
    expect(locationOf(result)).toBe("/app/workspace/apps/todos");
  });

  it("files the todo under the aspect, chapter and goal picked", async () => {
    await action(
      actionArgs(
        PATH,
        { intent: "update", ...FIELDS, aspect: "2", chapter: "", goal: "10" },
        PARAMS,
      ),
    );

    expect(updateArgs()).toMatchObject({
      aspect_ref_id: { should_change: true, value: "2" },
      chapter_ref_id: { should_change: true, value: undefined },
      goal_ref_id: { should_change: true, value: "10" },
    });
  });

  it.each([
    ["delay-1-day", "2026-06-16", "2026-06-19"],
    ["delay-1-week", "2026-06-22", "2026-06-25"],
    ["delay-1-month", "2026-07-15", "2026-07-18"],
  ])(
    "%s moves it from today, keeping the gap to its due date",
    async (intent, actionable, due) => {
      vi.useFakeTimers({ toFake: ["Date"] });
      vi.setSystemTime(new Date(2026, 5, 15, 10));

      await action(
        actionArgs(
          PATH,
          {
            intent,
            ...FIELDS,
            actionableDate: "2026-06-01",
            dueDate: "2026-06-04",
          },
          PARAMS,
        ),
      );

      expect(updateArgs()).toMatchObject({
        actionable_date: { should_change: true, value: actionable },
        due_date: { should_change: true, value: due },
      });
    },
  );

  it("makes the due date the new actionable date when there was none", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 5, 15, 10));

    await action(
      actionArgs(
        PATH,
        { intent: "delay-1-day", ...FIELDS, dueDate: "2026-06-04" },
        PARAMS,
      ),
    );

    expect(updateArgs()).toMatchObject({
      actionable_date: { value: "2026-06-16" },
      due_date: { value: "2026-06-16" },
    });
  });

  it("adds a note to the todo", async () => {
    apiClient.notes.noteCreate.mockResolvedValue({} as never);

    const result = await action(
      actionArgs(PATH, { intent: "create-note" }, PARAMS),
    );

    expect(apiClient.notes.noteCreate).toHaveBeenCalledWith({
      owner: "TodoTask:std:4",
      content: [],
    });
    expect(locationOf(result)).toBe(PATH);
  });

  it.each([
    ["archive", "todoTaskArchive"],
    ["remove", "todoTaskRemove"],
  ] as const)("%s goes back to the todos", async (intent, method) => {
    apiClient.todo[method].mockResolvedValue({} as never);

    const result = await action(actionArgs(PATH, { intent }, PARAMS));

    expect(apiClient.todo[method]).toHaveBeenCalledWith({ ref_id: "4" });
    expect(locationOf(result)).toBe("/app/workspace/apps/todos");
  });

  it.each(PUBLISH_INTENTS)(
    "does %s and stays on the todo",
    async (intent, form, method, args) => {
      apiClient.publish[method].mockResolvedValue({} as never);

      const result = await action(
        actionArgs(PATH, { intent, ...form }, PARAMS),
      );

      expect(apiClient.publish[method]).toHaveBeenCalledWith(args);
      expect(locationOf(result)).toBe(PATH);
    },
  );

  it("shows what the WebAPI refused on the form", async () => {
    apiClient.todo.todoTaskUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await action(actionArgs(PATH, { intent: "update", ...FIELDS }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
