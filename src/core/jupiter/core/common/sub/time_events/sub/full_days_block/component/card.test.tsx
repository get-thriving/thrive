import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  type BigPlanMilestoneEntry,
  type EntityLink,
  OccasionKind,
  type PersonOccasionEntry,
  type ScheduleFullDaysEventEntry,
} from "@jupiter/webapi-client";

import { TimeEventFullDaysBlockCard } from "#/core/common/sub/time_events/sub/full_days_block/component/card";
import {
  aFullDaysBlock,
  aFullDaysEntry,
} from "#/core/common/sub/time_events/testing/full-days-entry";
import { renderWithProviders } from "#/core/testing/render";

describe("TimeEventFullDaysBlockCard", () => {
  it("names a vacation, and leads to its block", async () => {
    renderWithProviders(
      <TimeEventFullDaysBlockCard entry={aFullDaysEntry()} />,
    );

    expect(
      (
        await screen.findByRole("link", { name: "Summer in Crete" })
      ).getAttribute("href"),
    ).toBe("/app/workspace/calendar/time-event/full-days-block/11");
  });

  it("names an event of a schedule, and where it is", async () => {
    renderWithProviders(
      <TimeEventFullDaysBlockCard
        entry={aFullDaysEntry({
          time_event: aFullDaysBlock({
            owner: "ScheduleEventFullDays:std:5" as EntityLink,
          }),
          entry: {
            event: { name: "Conference" },
            location: { name: "Lisbon" },
          } as unknown as ScheduleFullDaysEventEntry,
        })}
      />,
    );

    expect(await screen.findByText("Conference")).toBeTruthy();
    expect(screen.getByText("@Lisbon")).toBeTruthy();
  });

  it("names the occasion of a contact, and a milestone", async () => {
    renderWithProviders(
      <>
        <TimeEventFullDaysBlockCard
          entry={aFullDaysEntry({
            time_event: aFullDaysBlock({
              owner: "Occasion:std:6" as EntityLink,
            }),
            entry: {
              occasion_time_event: aFullDaysBlock(),
              contact: { name: "Bob" },
              occasion: { kind: OccasionKind.BIRTHDAY, name: "Birthday" },
            } as unknown as PersonOccasionEntry,
          })}
        />
        <TimeEventFullDaysBlockCard
          entry={aFullDaysEntry({
            time_event: aFullDaysBlock({
              ref_id: "12" as never,
              owner: "BigPlanMilestone:std:7" as EntityLink,
            }),
            entry: {
              big_plan_milestone: { name: "Launch" },
            } as unknown as BigPlanMilestoneEntry,
          })}
        />
      </>,
    );

    expect(await screen.findByText("Bob's Birthday on '26'")).toBeTruthy();
    expect(screen.getByText("Launch")).toBeTruthy();
  });
});
