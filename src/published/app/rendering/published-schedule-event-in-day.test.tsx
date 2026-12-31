import type { Timezone } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  anInDayEvent,
  aStream,
} from "@jupiter/core/apps/schedule/testing/schedule";
import { anInDayBlock } from "@jupiter/core/common/sub/time_events/testing/in-day-entry";
import { aUser } from "@jupiter/core/users/testing/user";
import { renderWithProviders } from "@jupiter/core/testing/render";

import { PublishedScheduleEventInDayView } from "~/rendering/published-schedule-event-in-day";

describe("PublishedScheduleEventInDayView", () => {
  it("shows the event, at its time in the viewer's zone, to read only", async () => {
    renderWithProviders(
      <PublishedScheduleEventInDayView
        scheduleEventInDay={anInDayEvent("1")}
        timeEventInDayBlock={anInDayBlock()}
        scheduleStream={aStream("2", "Work")}
        tags={[]}
        contacts={[]}
        location={null}
        note={null}
      />,
      {
        topLevelInfo: {
          user: aUser({ timezone: "Europe/Bucharest" as Timezone }),
        },
      },
    );

    const name = await screen.findByDisplayValue("Dentist");
    expect(name).toBeDisabled();
    // 09:30 in UTC is 12:30 in Bucharest in June.
    expect(screen.getByLabelText("Start Time")).toHaveValue("12:30");
    expect(screen.getByText("No note.")).toBeTruthy();
  });
});
