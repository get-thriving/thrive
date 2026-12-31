import type { EntityId, TimePlanActivity } from "@jupiter/webapi-client";
import { screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { CreateInPlanPanel } from "#/core/apps/time_plans/component/create-in-plan-panel";
import { CREATE_TODO_TASK } from "#/core/apps/time_plans/store/mutations/create-entities";
import { inAPlan } from "#/core/apps/time_plans/testing/in-a-plan";
import { SectionCard } from "#/core/infra/component/section-card";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { renderWithProviders } from "#/core/testing/render";

const PLAN = "/app/workspace/apps/time-plans/9";

function answerWith(body: unknown, status = 200) {
  const fetchMock = vi.fn(
    async () => new Response(JSON.stringify(body), { status }),
  );
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

const CREATED = {
  theType: "no-error-some-data",
  data: {
    new_todo_task: { ref_id: "3" },
    new_inbox_task: { ref_id: "4" },
    new_time_plan_activity: { ref_id: "77" as EntityId } as TimePlanActivity,
  },
};

let built = 0;

function show(
  options: {
    parentActivityRefId?: string;
    extraFields?: Record<string, string>;
  } = {},
) {
  return renderWithProviders(
    <CreateInPlanPanel
      page="new-todo-task"
      mutation={CREATE_TODO_TASK}
      {...options}
    >
      {(form) => {
        built += 1;
        return (
          <SectionCard id="todo" title="New Todo">
            <input name="name" defaultValue="Water the plants" />
            <span>{form.inputsEnabled ? "ready" : "busy"}</span>
            <span>{form.actionResult ? "failed" : "fine"}</span>
            <button type="submit" name="intent" value="create">
              Make it
            </button>
            <button
              type="submit"
              name="intent"
              value={CREATE_AND_ANOTHER_INTENT}
            >
              Make another
            </button>
          </SectionCard>
        );
      }}
    </CreateInPlanPanel>,
    {
      path: `${PLAN}/new-todo-task?time-plan%5Bview%5D=list`,
      pattern: "/app/workspace/apps/time-plans/:id/new-todo-task",
      wrapper: inAPlan(),
      routes: [
        {
          path: "/app/workspace/apps/time-plans/:id/:activityId",
          Component: () => <p>Activity page</p>,
        },
      ],
    },
  );
}

describe("CreateInPlanPanel", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("makes it and its activity, and goes on to the activity", async () => {
    const fetchMock = answerWith(CREATED);
    const { user } = show({ extraFields: { bigPlanRefId: "5" } });

    await user.click(screen.getByRole("button", { name: "Make it" }));

    expect(await screen.findByText("Activity page")).toBeInTheDocument();
    const [action, init] = fetchMock.mock.calls[0] as unknown as [
      string,
      RequestInit,
    ];
    expect(action).toBe(CREATE_TODO_TASK.action);
    expect(Object.fromEntries(new URLSearchParams(String(init.body)))).toEqual(
      expect.objectContaining({
        name: "Water the plants",
        bigPlanRefId: "5",
        timePlanRefId: "9",
      }),
    );
  });

  it("puts up a fresh form for another", async () => {
    answerWith(CREATED);
    const { user } = show();
    const before = built;

    await user.click(screen.getByRole("button", { name: "Make another" }));

    await waitFor(() => expect(built).toBeGreaterThan(before));
    expect(screen.queryByText("Activity page")).not.toBeInTheDocument();
  });

  it("takes the inputs away while it saves", async () => {
    let answer: (response: Response) => void = () => {};
    vi.stubGlobal(
      "fetch",
      vi.fn(
        () =>
          new Promise<Response>((resolve) => {
            answer = resolve;
          }),
      ),
    );
    const { user } = show();

    expect(screen.getByText("ready")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Make it" }));

    expect(await screen.findByText("busy")).toBeInTheDocument();
    answer(new Response(JSON.stringify(CREATED)));
    expect(await screen.findByText("Activity page")).toBeInTheDocument();
  });

  it("shows the form what failed", async () => {
    answerWith({}, 500);
    const { user } = show();

    await user.click(screen.getByRole("button", { name: "Make it" }));

    expect(await screen.findByText("failed")).toBeInTheDocument();
    expect(screen.queryByText("Activity page")).not.toBeInTheDocument();
  });

  it("goes back to the plan, keeping its view", () => {
    show();

    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe(`${PLAN}?time-plan%5Bview%5D=list`);
  });

  it("goes back to the activity it was opened from", () => {
    show({ parentActivityRefId: "12" });

    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe(`${PLAN}/12?time-plan%5Bview%5D=list`);
  });
});
