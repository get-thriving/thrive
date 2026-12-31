import type {
  BigPlan,
  EntityLink,
  Person,
  TimeEventFullDaysBlock,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { TimeEventSourceLink } from "#/core/common/sub/time_events/component/source-link";
import { aFullDaysBlock } from "#/core/common/sub/time_events/testing/full-days-entry";
import { renderWithProviders } from "#/core/testing/render";

const WHERE: Array<[string, string]> = [
  ["ScheduleEventInDay", "/app/workspace/calendar/schedule/event-in-day/7"],
  ["BigPlan", "/app/workspace/apps/big-plans/7"],
  ["TodoTask", "/app/workspace/apps/todos/7"],
  ["Habit", "/app/workspace/apps/habits/habits/7"],
  ["Chore", "/app/workspace/apps/chores/chores/7"],
  ["TimePlanActivity", "/app/workspace/apps/time-plans/no-parent/7"],
  [
    "ScheduleEventFullDays",
    "/app/workspace/calendar/schedule/event-full-days/7",
  ],
  ["Occasion", "/app/workspace/apps/prm/persons/2/occasions/7"],
  ["Vacation", "/app/workspace/apps/vacations/vacation/7"],
  ["BigPlanMilestone", "/app/workspace/apps/big-plans/5/milestones/7"],
];

function block(owner: string): TimeEventFullDaysBlock {
  return aFullDaysBlock({ owner: `${owner}:std:7` as EntityLink });
}

describe("TimeEventSourceLink", () => {
  it.each(WHERE)("leads from a time of a %s to it", async (owner, href) => {
    renderWithProviders(
      <TimeEventSourceLink
        timeEvent={block(owner)}
        extraInfo={{
          person: { ref_id: "2" } as Person,
          bigPlan: { ref_id: "5" } as BigPlan,
        }}
      />,
    );

    expect(
      (await screen.findByRole("link", { name: "Link" })).getAttribute("href"),
    ).toBe(href);
  });

  it("does not know a time of anything else", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    renderWithProviders(<TimeEventSourceLink timeEvent={block("Note")} />);

    expect(
      await screen.findAllByText(/Unknown time event owner type: Note/u),
    ).not.toHaveLength(0);
  });
});
