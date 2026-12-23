import { ScheduleStreamSource } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it } from "vitest";

import { ScheduleEventFullDaysEditor } from "#/core/apps/schedule/sub/event_full_days/component/editor";
import { aFullDaysEvent, aStream } from "#/core/apps/schedule/testing/schedule";
import { aFieldError } from "#/core/infra/action-result";
import { aFullDaysBlock } from "#/core/common/sub/time_events/testing/full-days-entry";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function Editor(props: {
  corePropertyEditable: boolean;
  streamRefId?: string;
}) {
  const [durationDays, setDurationDays] = useState(7);
  return (
    <ScheduleEventFullDaysEditor
      scheduleEventFullDays={aFullDaysEvent("3", {
        schedule_stream_ref_id: (props.streamRefId ?? "1") as never,
      })}
      timeEventFullDaysBlock={aFullDaysBlock()}
      allScheduleStreams={[aStream("1", "Work"), aStream("2", "Home")]}
      tags={[]}
      contacts={[]}
      allTags={[]}
      allContacts={[]}
      inputsEnabled
      corePropertyEditable={props.corePropertyEditable}
      topLevelInfo={makeTopLevelInfo()}
      actionResult={aFieldError("/duration_days", "Too long")}
      durationDays={durationDays}
      onDurationDaysChange={setDurationDays}
    />
  );
}

describe("ScheduleEventFullDaysEditor", () => {
  it("edits the event's name, stream, start and length", async () => {
    const { user } = renderWithProviders(<Editor corePropertyEditable />);

    expect(await screen.findByText("Too long")).toBeTruthy();
    expect(input("name").value).toBe("Conference");
    expect(input("scheduleStreamRefId").value).toBe("1");
    expect(input("startDate").value).toBe("2026-06-01");
    expect(input("durationDays").value).toBe("7");
    expect(screen.getByRole("button", { name: "7d" }).className).toContain(
      "contained",
    );

    await user.click(screen.getByRole("button", { name: "3d" }));
    expect(input("durationDays").value).toBe("3");
    await user.click(screen.getByRole("button", { name: "1d" }));
    expect(input("durationDays").value).toBe("1");
    await user.clear(input("durationDays"));
    await user.type(input("durationDays"), "12");
    expect(input("durationDays").value).toBe("12");

    expect(screen.getByRole("button", { name: "Save" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Change Stream" })).toBeEnabled();
  });

  it("keeps what an outside calendar says of the event", async () => {
    renderWithProviders(<Editor corePropertyEditable={false} />);

    await screen.findByText("Properties");
    expect(input("name")).toBeDisabled();
    expect(input("startDate")).toBeDisabled();
    expect(input("durationDays").readOnly).toBe(true);
    expect(screen.getByRole("button", { name: "3d" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  });

  it("shows no stream for an event in a stream it does not know", async () => {
    renderWithProviders(<Editor corePropertyEditable streamRefId="9" />);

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
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(input("durationDays").value).toBe("7");
  });
});
