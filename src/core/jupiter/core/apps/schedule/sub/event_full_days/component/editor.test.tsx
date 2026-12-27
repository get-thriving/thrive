import { ScheduleStreamSource } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  ScheduleEventFullDaysEditor,
  fullDaysDurationProblem,
  fullDaysStartDateProblem,
} from "#/core/apps/schedule/sub/event_full_days/component/editor";
import { aFullDaysEvent, aStream } from "#/core/apps/schedule/testing/schedule";
import { aFieldError } from "#/core/infra/action-result";
import { aFullDaysBlock } from "#/core/common/sub/time_events/testing/full-days-entry";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const PATH = "/app/workspace/calendar/schedule/event-full-days/3";

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(
  options: { corePropertyEditable?: boolean; streamRefId?: string } = {},
) {
  const posts = recordPosts({ theType: "no-error-no-data" });
  const rendered = renderWithProviders(
    <ScheduleEventFullDaysEditor
      action={PATH}
      scheduleEventFullDays={aFullDaysEvent("3", {
        schedule_stream_ref_id: (options.streamRefId ?? "1") as never,
      })}
      timeEventFullDaysBlock={aFullDaysBlock()}
      allScheduleStreams={[aStream("1", "Work"), aStream("2", "Home")]}
      tags={[]}
      contacts={[]}
      allTags={[]}
      allContacts={[]}
      inputsEnabled
      corePropertyEditable={options.corePropertyEditable ?? true}
      topLevelInfo={makeTopLevelInfo()}
      actionResult={aFieldError("/schedule_stream_ref_id", "No such stream")}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

describe("fullDaysStartDateProblem", () => {
  it.each([
    ["2026-06-01", null],
    ["", "An event needs a start date"],
  ])("finds %o %o", (value, problem) => {
    expect(fullDaysStartDateProblem(value)).toBe(problem);
  });
});

describe("fullDaysDurationProblem", () => {
  it.each([
    [3, null],
    [0, "An event lasts at least a day"],
    [null, "An event needs a length"],
    [Number.NaN, "An event needs a length"],
  ])("finds %o %o", (value, problem) => {
    expect(fullDaysDurationProblem(value)).toBe(problem);
  });
});

describe("ScheduleEventFullDaysEditor", () => {
  it("shows the event's name, stream, start and length, with no Save", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Conference",
    );
    expect(screen.getByText("No such stream")).toBeTruthy();
    expect(input("scheduleStreamRefId").value).toBe("1");
    expect(input("startDate").value).toBe("2026-06-01");
    expect(input("durationDays").value).toBe("7");
    expect(screen.getByRole("button", { name: "7d" }).className).toContain(
      "contained",
    );
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(screen.getByRole("button", { name: "Change Stream" })).toBeEnabled();
  });

  it("saves the name as its row", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Summit{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Summit" });
  });

  it("saves the start date as its row", async () => {
    const { posts } = show();

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(input("startDate"), { target: { value: "2026-06-03" } });

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "start-date", startDate: "2026-06-03" });
  });

  it("saves a length picked", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "3d" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "duration", durationDays: "3" });
    expect(input("durationDays").value).toBe("3");
  });

  it("saves a length typed, once the typing stops", async () => {
    const { posts } = show();

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(input("durationDays"), { target: { value: "12" } });

    await expect
      .poll(() => posts.last(), { timeout: 2000 })
      .toEqual({ intent: "row", row: "duration", durationDays: "12" });
  });

  it("holds a length that is not there", async () => {
    const { posts } = show();

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(input("durationDays"), { target: { value: "" } });

    expect(
      await screen.findByText(/An event needs a length/u, undefined, {
        timeout: 2000,
      }),
    ).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("keeps what an outside calendar says of the event", async () => {
    show({ corePropertyEditable: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(input("startDate")).toBeDisabled();
    expect(input("durationDays").readOnly).toBe(true);
    expect(screen.getByRole("button", { name: "3d" })).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Change Stream" }),
    ).toBeDisabled();
  });

  it("shows no stream for an event in a stream it does not know", async () => {
    show({ streamRefId: "9" });

    await screen.findByText("Properties");
    expect(screen.getByDisplayValue("—")).toBeDisabled();
    expect(
      document.querySelector("input[name='scheduleStreamRefId']"),
    ).toBeNull();
  });

  it("takes the actions it is given in place of its own", async () => {
    renderWithProviders(
      <ScheduleEventFullDaysEditor
        scheduleEventFullDays={aFullDaysEvent("3", {
          source: ScheduleStreamSource.EXTERNAL_ICAL,
        })}
        timeEventFullDaysBlock={aFullDaysBlock()}
        allScheduleStreams={[aStream("1", "Work")]}
        tags={[]}
        contacts={[]}
        allTags={[]}
        allContacts={[]}
        inputsEnabled={false}
        corePropertyEditable={false}
        topLevelInfo={makeTopLevelInfo()}
        actions={<button type="button">Open original</button>}
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Open original" }),
    ).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Change Stream" })).toBeNull();
    expect(input("durationDays").value).toBe("7");
  });
});
