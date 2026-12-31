import type { Timezone } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { useState } from "react";
import { useSearchParams } from "react-router";
import { describe, expect, it } from "vitest";

import type { InDayBlockStartValue } from "#/core/common/sub/time_events/sub/in_day_block/component/inline-editor";
import {
  TimeEventInDayBlockInlineEditor,
  inDayBlockDurationProblem,
  inDayBlockStartProblem,
  timeEventInDayBlockLocation,
} from "#/core/common/sub/time_events/sub/in_day_block/component/inline-editor";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PATH = timeEventInDayBlockLocation("21");

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function Query() {
  const [query] = useSearchParams();
  return <p>query {query.toString()}</p>;
}

function Editor(props: {
  inputsEnabled: boolean;
  timezone: Timezone;
  calendarStart?: InDayBlockStartValue | null;
}) {
  const [calendarStart, setCalendarStart] = useState(
    props.calendarStart ?? null,
  );
  const [calendarDurationMins, setCalendarDurationMins] = useState<
    number | null
  >(null);
  return (
    <>
      <Query />
      <button
        type="button"
        onClick={() =>
          setCalendarStart({ startDate: "2026-06-16", startTimeInDay: "14:00" })
        }
      >
        Drag the block
      </button>
      <button type="button" onClick={() => setCalendarDurationMins(90)}>
        Stretch the block
      </button>
      <TimeEventInDayBlockInlineEditor
        action={PATH}
        title="Properties"
        name="Stand-up"
        nameAdornment={<span>The source</span>}
        inDayBlock={anInDayBlock({
          start_date: "2026-06-15" as never,
          start_time_in_day: "23:30" as never,
          buffer_before_mins: 5,
        })}
        timezone={props.timezone}
        inputsEnabled={props.inputsEnabled}
        actions={<button type="button">Remove Event</button>}
        calendarStart={calendarStart}
        calendarDurationMins={calendarDurationMins}
      />
    </>
  );
}

function show(
  options: {
    inputsEnabled?: boolean;
    timezone?: string;
    calendarStart?: InDayBlockStartValue | null;
  } = {},
) {
  const posts = recordPosts({ theType: "no-error-no-data" });
  const rendered = renderWithProviders(
    <Editor
      inputsEnabled={options.inputsEnabled ?? true}
      timezone={(options.timezone ?? "UTC") as Timezone}
      calendarStart={options.calendarStart}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

describe("inDayBlockStartProblem", () => {
  it.each([
    ["2026-06-15", "09:30", null],
    ["", "09:30", "A time block needs a start date and time"],
    ["2026-06-15", "", "A time block needs a start date and time"],
  ])("finds %o at %o %o", (startDate, startTimeInDay, problem) => {
    expect(inDayBlockStartProblem({ startDate, startTimeInDay })).toBe(problem);
  });
});

describe("inDayBlockDurationProblem", () => {
  it.each([
    [30, null],
    [0, "A time block lasts at least a minute"],
    [null, "A time block needs a duration"],
  ])("finds %o %o", (value, problem) => {
    expect(inDayBlockDurationProblem(value)).toBe(problem);
  });
});

describe("TimeEventInDayBlockInlineEditor", () => {
  it("shows when the block is, in the time zone of the user, with no Save", async () => {
    show({ timezone: "Europe/Bucharest" });

    expect(await screen.findByText("Properties")).toBeTruthy();
    expect(input("name").value).toBe("Stand-up");
    expect(screen.getByText("The source")).toBeTruthy();
    // 23:30 UTC is 02:30 the next day in Bucharest in the summer.
    expect(input("startDate").value).toBe("2026-06-16");
    expect(input("startTimeInDay").value).toBe("02:30");
    expect(input("durationMins").value).toBe("45");
    expect(input("bufferBeforeMins").value).toBe("5");
    expect(input("bufferAfterMins").value).toBe("");
    expect(
      screen.getByText(
        "query sourceStartDate=2026-06-16&sourceStartTimeInDay=02%3A30&sourceDurationMins=45",
      ),
    ).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(screen.getByRole("button", { name: "Remove Event" })).toBeTruthy();
  });

  it("saves the start date and time together, in the user's time zone", async () => {
    const { posts } = show({ timezone: "Europe/Bucharest" });

    await screen.findByText("Properties");
    fireEvent.change(input("startDate"), { target: { value: "2026-06-17" } });

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "start",
        startDate: "2026-06-17",
        startTimeInDay: "02:30",
        userTimezone: "Europe/Bucharest",
      });
  });

  it("holds a start with no time", async () => {
    const { posts } = show();

    await screen.findByText("Properties");
    fireEvent.change(input("startTimeInDay"), { target: { value: "" } });

    expect(
      await screen.findByText(/A time block needs a start date and time/u),
    ).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("saves a duration picked", async () => {
    const { user, posts } = show();

    await screen.findByText("Properties");
    await user.click(screen.getAllByRole("button", { name: "60m" })[0]);

    await expect
      .poll(() => posts.last(), { timeout: 2000 })
      .toEqual({ intent: "row", row: "duration", durationMins: "60" });
  });

  it("saves both buffers together", async () => {
    const { user, posts } = show();

    await screen.findByRole("button", { name: "Remove Event" });
    await user.click(screen.getAllByRole("button", { name: "15m" })[1]);

    await expect
      .poll(() => posts.last(), { timeout: 2000 })
      .toEqual({
        intent: "row",
        row: "buffers",
        bufferBeforeMins: "15",
        bufferAfterMins: "",
      });
  });

  it("moves and stretches the block as the calendar says", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Drag the block" }),
    );
    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "start",
        startDate: "2026-06-16",
        startTimeInDay: "14:00",
        userTimezone: "UTC",
      });

    await user.click(screen.getByRole("button", { name: "Stretch the block" }));
    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "duration", durationMins: "90" });
  });

  it("does not move to a start it was opened with", async () => {
    const { posts } = show({
      calendarStart: { startDate: "2026-06-20", startTimeInDay: "08:00" },
    });

    await screen.findByText("Properties");
    expect(input("startDate").value).toBe("2026-06-15");
    expect(posts.all).toHaveLength(0);
  });

  it("turns the fields off, the start time among them, when inputs are off", async () => {
    show({ inputsEnabled: false });

    await screen.findByText("Properties");
    expect(screen.getByLabelText("Start Date")).toBeDisabled();
    expect(screen.getByLabelText("Start Time")).toBeDisabled();
  });
});
