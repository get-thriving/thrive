import { screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it } from "vitest";

import { ScheduleEventInDayEditor } from "#/core/apps/schedule/sub/event_in_day/component/editor";
import { anInDayEvent, aStream } from "#/core/apps/schedule/testing/schedule";
import { aFieldError } from "#/core/infra/action-result";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function Editor(props: { corePropertyEditable: boolean }) {
  const [startDate, setStartDate] = useState("2026-06-15");
  const [startTime, setStartTime] = useState("09:30");
  const [durationMins, setDurationMins] = useState(45);
  const [before, setBefore] = useState<number | null>(null);
  const [after, setAfter] = useState<number | null>(15);
  return (
    <ScheduleEventInDayEditor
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
      actionResult={aFieldError("/start_time_in_day", "Not a time")}
      startDate={startDate}
      startTimeInDay={startTime}
      durationMins={durationMins}
      bufferBeforeMins={before}
      bufferAfterMins={after}
      onStartDateChange={setStartDate}
      onStartTimeInDayChange={setStartTime}
      onDurationMinsChange={setDurationMins}
      onBufferBeforeMinsChange={setBefore}
      onBufferAfterMinsChange={setAfter}
    />
  );
}

describe("ScheduleEventInDayEditor", () => {
  it("edits the event's name, start and length, in the user's time zone", async () => {
    const { user } = renderWithProviders(<Editor corePropertyEditable />);

    expect(await screen.findByText("Not a time")).toBeTruthy();
    expect(input("name").value).toBe("Dentist");
    expect(input("userTimezone").value).toBe(makeTopLevelInfo().user.timezone);
    expect(input("startDate").value).toBe("2026-06-15");
    expect(input("startTimeInDay").value).toBe("09:30");
    expect(input("durationMins").value).toBe("45");

    await user.clear(input("startTimeInDay"));
    await user.type(input("startTimeInDay"), "10:15");
    expect(input("startTimeInDay").value).toBe("10:15");
    // The first presets are the duration's; the buffers have their own.
    await user.click(screen.getAllByRole("button", { name: "30m" })[0]);
    expect(input("durationMins").value).toBe("30");
    expect(screen.getByRole("button", { name: "Save" })).toBeEnabled();
  });

  it("keeps what an outside calendar says of the event", async () => {
    renderWithProviders(<Editor corePropertyEditable={false} />);

    await screen.findByText("Properties");
    expect(input("name")).toBeDisabled();
    expect(input("startDate")).toBeDisabled();
    expect(input("startTimeInDay").readOnly).toBe(true);
    for (const preset of screen.getAllByRole("button", { name: "30m" })) {
      expect(preset).toBeDisabled();
    }
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  });
});
