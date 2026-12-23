import type { EntityId, TimePlanActivity } from "@jupiter/webapi-client";
import { act, screen, waitFor } from "@testing-library/react";
import { SnackbarProvider } from "notistack";
import { afterEach, describe, expect, it, vi } from "vitest";

import { TimePlanStoreProvider } from "#/core/apps/time_plans/store/context";
import {
  type TimePlanCreateIntentsOptions,
  useTimePlanCreateIntents,
} from "#/core/apps/time_plans/store/create-intents";
import { CREATE_TODO_TASK } from "#/core/apps/time_plans/store/mutations/create-entities";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { renderWithProviders } from "#/core/testing/render";

const PLAN = "/app/workspace/apps/time-plans/9";

function Form(props: { options: TimePlanCreateIntentsOptions }) {
  const { intentHandlers, inFlight, error, formKey } = useTimePlanCreateIntents(
    CREATE_TODO_TASK,
    props.options,
  );

  function submit(intent: string) {
    const formData = new FormData();
    formData.set("intent", intent);
    formData.set("name", "Water the plants");
    intentHandlers[intent](formData);
  }

  return (
    <div>
      <button onClick={() => submit("create")}>Create</button>
      <button onClick={() => submit(CREATE_AND_ANOTHER_INTENT)}>
        Create & Another
      </button>
      <span>form {formKey}</span>
      {inFlight && <span>saving</span>}
      {error && <span>failed</span>}
    </div>
  );
}

function renderForm(options: Partial<TimePlanCreateIntentsOptions> = {}) {
  return renderWithProviders(
    <SnackbarProvider>
      <TimePlanStoreProvider sources={{}}>
        <Form
          options={{
            timePlanRefId: "9",
            timePlanView: new URLSearchParams("time-plan[view]=list"),
            ...options,
          }}
        />
      </TimePlanStoreProvider>
    </SnackbarProvider>,
    {
      path: PLAN,
      routes: [
        { path: `${PLAN}/:activityId`, Component: () => <p>Activity page</p> },
      ],
    },
  );
}

function answerWith(body: unknown, status = 200) {
  const fetchMock = vi
    .fn()
    .mockResolvedValue(new Response(JSON.stringify(body), { status }));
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

describe("useTimePlanCreateIntents", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("creates the entity and goes on to its activity, keeping the view", async () => {
    const fetchMock = answerWith(CREATED);
    const { user } = renderForm({ extraFields: { bigPlanRefId: "5" } });

    await user.click(screen.getByRole("button", { name: "Create" }));

    expect(await screen.findByText("Activity page")).toBeInTheDocument();
    const [action, init] = fetchMock.mock.calls[0];
    expect(action).toBe(CREATE_TODO_TASK.action);
    expect(Object.fromEntries(new URLSearchParams(String(init.body)))).toEqual({
      name: "Water the plants",
      bigPlanRefId: "5",
      timePlanRefId: "9",
    });
  });

  it("puts up a fresh form for another", async () => {
    answerWith(CREATED);
    const { user } = renderForm();

    expect(screen.getByText("form 0")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Create & Another" }));

    expect(await screen.findByText("form 1")).toBeInTheDocument();
    expect(screen.queryByText("Activity page")).not.toBeInTheDocument();
  });

  it("goes to the activity it was told to, if any", async () => {
    answerWith(CREATED);
    const { user } = renderForm({ activityRefIdAfterCreate: "12" });

    await user.click(screen.getByRole("button", { name: "Create" }));

    expect(await screen.findByText("Activity page")).toBeInTheDocument();
  });

  it("stays on the form and shows the error when it fails", async () => {
    answerWith({}, 500);
    const { user } = renderForm();

    await user.click(screen.getByRole("button", { name: "Create" }));

    expect(await screen.findByText("failed")).toBeInTheDocument();
    expect(screen.queryByText("Activity page")).not.toBeInTheDocument();
    await waitFor(() => {
      expect(screen.queryByText("saving")).not.toBeInTheDocument();
    });
    await act(async () => {});
  });
});
