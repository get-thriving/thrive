import type {
  ChoreStack,
  HabitStack,
  TimePlanActivity,
} from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { aHabit } from "#/core/apps/habits/testing/habit";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/new-activity-time-event";
import { PLACE_TIME_EVENTS } from "#/core/apps/time_plans/store/mutations/place-time-events";
import type { TimePlanEntitySnapshot } from "#/core/apps/time_plans/store/store";
import { inAPlan } from "#/core/apps/time_plans/testing/in-a-plan";
import { renderRoute } from "#/core/testing/render";

const PLAN = "/app/workspace/apps/time-plans/tp";
const VIEW = "time-plan%5Bview%5D=list";

function anActivity(
  target: string,
  refId = "a",
  archived = false,
): TimePlanActivity {
  return {
    ref_id: refId,
    time_plan_ref_id: "tp",
    archived,
    target,
  } as unknown as TimePlanActivity;
}

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

function renderPage(
  snapshot: TimePlanEntitySnapshot,
  query = "timePlanActivityRefId=a&date=2026-06-15",
) {
  return renderRoute(page, {
    path: `${PLAN}/new-activity-time-event?${VIEW}&${query}`,
    pattern: "/app/workspace/apps/time-plans/:id/new-activity-time-event",
    wrapper: inAPlan(snapshot),
    routes: [
      {
        path: "/app/workspace/apps/time-plans/:id/:activityId",
        Component: () => <p>Activity page</p>,
      },
    ],
  });
}

function answerWith(body: unknown, status = 200) {
  const fetchMock = vi.fn(
    async () => new Response(JSON.stringify(body), { status }),
  );
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function posted(fetchMock: ReturnType<typeof answerWith>) {
  const [action, init] = fetchMock.mock.calls[0] as unknown as [
    string,
    RequestInit,
  ];
  return {
    action,
    fields: Object.fromEntries(new URLSearchParams(String(init.body))),
  };
}

const PLACED = {
  theType: "no-error-some-data",
  data: { new_time_events: [] },
};

// The stack Morning has Run and Stretch; Run is in the plan, as activity r.
const MORNING = {
  activities: [anActivity("HabitStack:std:s"), anActivity("Habit:std:1", "r")],
  habitStacks: [{ ref_id: "s", name: "Morning" } as HabitStack],
  habits: [
    aHabit("1", "Run", { stack_ref_id: "s" as never }),
    aHabit("2", "Stretch", { stack_ref_id: "s" as never }),
  ],
};

describe("the page that places an activity in the calendar", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it.each([
    [
      "HabitStack:std:s",
      { habitStacks: [{ ref_id: "s", name: "Morning" } as HabitStack] },
      "Morning",
    ],
    [
      "ChoreStack:std:s",
      { choreStacks: [{ ref_id: "s", name: "Saturday" } as ChoreStack] },
      "Saturday",
    ],
  ])(
    "names the event of a %s activity after the stack",
    async (target, rest, name) => {
      renderPage({ activities: [anActivity(target)], ...rest });

      expect(
        await screen.findByRole("button", { name: "Create" }),
      ).toBeTruthy();
      expect(field("name")).toHaveValue(name);
    },
  );

  it("starts on the day asked for", async () => {
    renderPage({
      activities: [anActivity("ChoreStack:std:s")],
      choreStacks: [{ ref_id: "s", name: "Saturday" } as ChoreStack],
    });
    await screen.findByRole("button", { name: "Create" });

    expect(field("startDate")).toHaveValue("2026-06-15");
  });

  it("names the duration's box by its label", async () => {
    renderPage({
      activities: [anActivity("ChoreStack:std:s")],
      choreStacks: [{ ref_id: "s", name: "Saturday" } as ChoreStack],
    });
    await screen.findByRole("button", { name: "Create" });

    expect(screen.getByLabelText("Duration (Mins)")).toBe(
      field("durationMins"),
    );
  });

  it("places the activity, and goes on to it", async () => {
    const fetchMock = answerWith(PLACED);
    const { user } = renderPage({ activities: [anActivity("TodoTask:std:t")] });

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(await screen.findByText("Activity page")).toBeTruthy();
    const { action, fields } = posted(fetchMock);
    expect(action).toBe(PLACE_TIME_EVENTS.action);
    expect(fields).toMatchObject({
      timePlanActivityRefId: "a",
      startDate: "2026-06-15",
      durationMins: "60",
      extraPlacements: "",
    });
  });

  it("places it when and for as long as asked", async () => {
    const fetchMock = answerWith(PLACED);
    const { user } = renderPage({ activities: [anActivity("TodoTask:std:t")] });
    await screen.findByRole("button", { name: "Create" });

    fireEvent.change(field("startDate"), { target: { value: "2026-06-18" } });
    fireEvent.change(field("startTimeInDay"), { target: { value: "07:45" } });
    await user.click(screen.getAllByRole("button", { name: "30m" })[0]);
    await user.click(screen.getByRole("button", { name: "Create" }));

    expect(await screen.findByText("Activity page")).toBeTruthy();
    expect(posted(fetchMock).fields).toMatchObject({
      startDate: "2026-06-18",
      startTimeInDay: "07:45",
      durationMins: "30",
    });
  });

  it("places a habit stack's event on its members' activities in the plan", async () => {
    const fetchMock = answerWith(PLACED);
    const { user } = renderPage(MORNING);

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(await screen.findByText("Activity page")).toBeTruthy();
    expect(posted(fetchMock).fields).toMatchObject({
      timePlanActivityRefId: "r",
    });
  });

  it("goes on to a stack with none of its members in the plan, placing nothing", async () => {
    const fetchMock = answerWith(PLACED);
    const { user } = renderPage({
      ...MORNING,
      activities: [anActivity("HabitStack:std:s")],
    });

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(await screen.findByText("Activity page")).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("stays when it cannot place it", async () => {
    answerWith({}, 500);
    const { user } = renderPage({ activities: [anActivity("TodoTask:std:t")] });

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(
      await screen.findAllByText("Could not save that! Please try again!"),
    ).not.toHaveLength(0);
    expect(screen.queryByText("Activity page")).toBeNull();
  });

  it("starts where the event it copies is, for as long", async () => {
    renderPage(
      { activities: [anActivity("TodoTask:std:t")] },
      "timePlanActivityRefId=a&sourceStartDate=2026-06-17&sourceStartTimeInDay=08:15&sourceDurationMins=30",
    );
    await screen.findByRole("button", { name: "Create" });

    expect(field("startDate")).toHaveValue("2026-06-17");
    expect(field("startTimeInDay")).toHaveValue("08:15");
    expect(field("durationMins")).toHaveValue(30);
  });

  it("takes no duration as none", async () => {
    const { user } = renderPage({ activities: [anActivity("TodoTask:std:t")] });

    await user.clear(await screen.findByLabelText("Duration (Mins)"));

    expect(field("durationMins")).toHaveValue(0);
  });

  it("starts today for a day that is not one", async () => {
    renderPage(
      { activities: [anActivity("TodoTask:std:t")] },
      "timePlanActivityRefId=a&date=soon",
    );
    await screen.findByRole("button", { name: "Create" });

    expect(field("startDate").value).toMatch(/^\d{4}-\d{2}-\d{2}$/u);
  });

  it("changes nothing for an archived activity", async () => {
    renderPage({ activities: [anActivity("TodoTask:std:t", "a", true)] });

    expect(
      await screen.findByRole("button", { name: "Create" }),
    ).toBeDisabled();
    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe(`${PLAN}?${VIEW}`);
  });

  it.each([
    ["that is not in the plan", "timePlanActivityRefId=a"],
    ["it is not told of", "date=2026-06-15"],
  ])("says so for an activity %s", async (_, query) => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    renderPage({ activities: [] }, query);

    expect(
      await screen.findByText(
        "There was an error creating the event in day! Please try again!",
      ),
    ).toBeTruthy();
  });
});
