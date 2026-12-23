import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { EntityLink, HabitEntry, Timezone } from "@jupiter/webapi-client";

import { TimeEventInDayBlockCard } from "#/core/common/sub/time_events/sub/in_day_block/component/card";
import {
  anInDayBlock,
  anInDayEntry,
} from "#/core/common/sub/time_events/testing/in-day-entry";
import { renderWithProviders } from "#/core/testing/render";

describe("TimeEventInDayBlockCard", () => {
  it("names an event of a schedule and where it is, and leads to its week on a big screen", async () => {
    renderWithProviders(
      <TimeEventInDayBlockCard
        entry={anInDayEntry()}
        userTimezone={"UTC" as Timezone}
      />,
    );

    expect(await screen.findByText("@Office")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Stand-up/u }).getAttribute("href"),
    ).toBe(
      "/app/workspace/calendar/time-event/in-day-block/21?date=2026-06-15&period=weekly",
    );
  });

  it("says when the time set aside for something else is", async () => {
    renderWithProviders(
      <TimeEventInDayBlockCard
        entry={anInDayEntry({
          time_event_in_tz: anInDayBlock({
            owner: "Habit:std:3" as EntityLink,
          }),
          entry: {} as HabitEntry,
        })}
        userTimezone={"UTC" as Timezone}
      />,
    );

    expect(await screen.findByText("On 2026-06-15 at 09:30")).toBeTruthy();
  });
});
