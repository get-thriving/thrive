import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  aFullDaysEvent,
  aStream,
} from "@jupiter/core/apps/schedule/testing/schedule";
import { aFullDaysBlock } from "@jupiter/core/common/sub/time_events/testing/full-days-entry";
import { renderWithProviders } from "@jupiter/core/testing/render";

import { PublishedScheduleEventFullDaysView } from "~/rendering/published-schedule-event-full-days";

describe("PublishedScheduleEventFullDaysView", () => {
  it("shows the event and its note, to read only", async () => {
    renderWithProviders(
      <PublishedScheduleEventFullDaysView
        scheduleEventFullDays={aFullDaysEvent("1")}
        timeEventFullDaysBlock={aFullDaysBlock()}
        scheduleStream={aStream("2", "Work")}
        tags={[]}
        contacts={[]}
        location={null}
        note={null}
      />,
    );

    const name = await screen.findByDisplayValue("Conference");
    expect(name).toBeDisabled();
    expect(screen.getByText("No note.")).toBeTruthy();
  });
});
