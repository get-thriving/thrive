import { fireEvent, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it } from "vitest";

import type { InDayStartValue } from "#/core/apps/schedule/sub/event_in_day/component/editor";
import {
  ScheduleEventInDayEditor,
  inDayDurationProblem,
  inDayStartProblem,
} from "#/core/apps/schedule/sub/event_in_day/component/editor";
import { anInDayEvent, aStream } from "#/core/apps/schedule/testing/schedule";
import { aFieldError } from "#/core/infra/action-result";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const PATH = "/app/workspace/calendar/schedule/event-in-day/3";
const TIMEZONE = makeTopLevelInfo().user.timezone;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function Editor(props: {
  corePropertyEditable: boolean;
  calendarStart?: InDayStartValue | null;
}) {
  const [calendarStart, setCalendarStart] = useState(
    props.calendarStart ?? null,
  );
  return (
    <>
      <button
        type="button"
        onClick={() =>
          setCalendarStart({ startDate: "2026-06-16", startTimeInDay: "14:00" })
        }
      >
        Double click a slot
      </button>
      <ScheduleEventInDayEditor
        action={PATH}
        scheduleEventInDay={anInDayEvent("3")}
        timeEventInDayBlock={anInDayBlock()}
        allScheduleStreams={[aStream("1", "Work")]}
        tags={[]}
        contacts={[]}
        allTags={[]}
        allContacts={[]}
        inputsEnabled
        corePropertyEditable={props.corePropertyEditable}
        topLevelInfo={makeTopLevelInfo()}
        actionResult={aFieldError("/schedule_stream_ref_id", "No such stream")}
        startDate="2026-06-15"
        startTimeInDay="09:30"
        durationMins={45}
        bufferBeforeMins={null}
        bufferAfterMins={15}
        calendarStart={calendarStart}
      />
    </>
  );
}

function show(
  options: {
    corePropertyEditable?: boolean;
    calendarStart?: InDayStartValue | null;
  } = {},
) {
  const posts = recordPosts({ theType: "no-error-no-data" });
  const rendered = renderWithProviders(
    <Editor
      corePropertyEditable={options.corePropertyEditable ?? true}
      calendarStart={options.calendarStart}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

describe("inDayStartProblem", () => {
  it.each([
    ["2026-06-15", "09:30", null],
    ["", "09:30", "An event needs a start date and time"],
    ["2026-06-15", "", "An event needs a start date and time"],
  ])("finds %o at %o %o", (startDate, startTimeInDay, problem) => {
    expect(inDayStartProblem({ startDate, startTimeInDay })).toBe(problem);
  });
});

describe("inDayDurationProblem", () => {
  it.each([
    [30, null],
    [0, "An event lasts at least a minute"],
    [null, "An event needs a duration"],
  ])("finds %o %o", (value, problem) => {
    expect(inDayDurationProblem(value)).toBe(problem);
  });
});

describe("ScheduleEventInDayEditor", () => {
  it("shows the event's name, start, length and buffers, with no Save", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Dentist",
    );
    expect(screen.getByText("No such stream")).toBeTruthy();
    expect(input("startDate").value).toBe("2026-06-15");
    expect(input("startTimeInDay").value).toBe("09:30");
    expect(input("durationMins").value).toBe("45");
    expect(input("bufferBeforeMins").value).toBe("");
    expect(input("bufferAfterMins").value).toBe("15");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(screen.getByRole("button", { name: "Change Stream" })).toBeEnabled();
  });

  it("saves the name as its row", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Gym{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Gym" });
  });

  it("saves the start date and time together, in the user's time zone", async () => {
    const { posts } = show();

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(input("startDate"), { target: { value: "2026-06-17" } });

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "start",
        startDate: "2026-06-17",
        startTimeInDay: "09:30",
        userTimezone: TIMEZONE,
      });
  });

  it("holds a start with no time", async () => {
    const { posts } = show();

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(input("startTimeInDay"), { target: { value: "" } });

    expect(
      await screen.findByText(/An event needs a start date and time/u),
    ).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("saves a duration picked", async () => {
    const { user, posts } = show();

    await screen.findByRole("textbox", { name: "Name" });
    // The first presets are the duration's; the buffers have their own.
    await user.click(screen.getAllByRole("button", { name: "30m" })[0]);

    await expect
      .poll(() => posts.last(), { timeout: 2000 })
      .toEqual({ intent: "row", row: "duration", durationMins: "30" });
  });

  it("holds a duration that is not there", async () => {
    const { posts } = show();

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(input("durationMins"), { target: { value: "" } });

    expect(
      await screen.findByText(/An event needs a duration/u, undefined, {
        timeout: 2000,
      }),
    ).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("saves both buffers together", async () => {
    const { user, posts } = show();

    await screen.findByRole("textbox", { name: "Name" });
    await user.click(screen.getAllByRole("button", { name: "None" })[1]);

    await expect
      .poll(() => posts.last(), { timeout: 2000 })
      .toEqual({
        intent: "row",
        row: "buffers",
        bufferBeforeMins: "",
        bufferAfterMins: "",
      });
  });

  it("moves to a slot double clicked on the calendar", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Double click a slot" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "start",
        startDate: "2026-06-16",
        startTimeInDay: "14:00",
        userTimezone: TIMEZONE,
      });
    expect(input("startTimeInDay").value).toBe("14:00");
  });

  it("does not move to a slot it was opened with", async () => {
    const { posts } = show({
      calendarStart: { startDate: "2026-06-20", startTimeInDay: "08:00" },
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(input("startDate").value).toBe("2026-06-15");
    expect(posts.all).toHaveLength(0);
  });

  it("keeps what an outside calendar says of the event", async () => {
    show({ corePropertyEditable: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(input("startDate")).toBeDisabled();
    expect(input("startTimeInDay").readOnly).toBe(true);
    for (const preset of screen.getAllByRole("button", { name: "30m" })) {
      expect(preset).toBeDisabled();
    }
    expect(
      screen.getByRole("button", { name: "Change Stream" }),
    ).toBeDisabled();
  });
});
