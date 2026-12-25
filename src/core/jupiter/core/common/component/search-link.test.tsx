import {
  type ADate,
  type EntityId,
  NamedEntityTag,
  type Timestamp,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SearchMatchLink } from "#/core/common/component/search-link";
import { aSearchMatch } from "#/core/common/sub/search/testing/search-match";
import { renderWithProviders } from "#/core/testing/render";

const TODAY = "2026-06-15" as ADate;

// Where a match of each kind that search can find leads.
const WHERE: Array<[NamedEntityTag, string, string]> = [
  [NamedEntityTag.TODO_TASK, "Todo Task", "/app/workspace/apps/todos/3"],
  [
    NamedEntityTag.WORKING_MEM,
    "Working Mem",
    "/app/workspace/apps/working-mem",
  ],
  [NamedEntityTag.TIME_PLAN, "Time Plan", "/app/workspace/apps/time-plans/3"],
  [
    NamedEntityTag.TIME_PLAN_ACTIVITY,
    "Time Plan Activity",
    "/app/workspace/apps/time-plans/no-parent/3",
  ],
  [
    NamedEntityTag.SCHEDULE_STREAM,
    "Schedule Stream",
    "/app/workspace/calendar/schedule/stream/3",
  ],
  [
    NamedEntityTag.SCHEDULE_EXPORT,
    "Schedule Export",
    "/app/workspace/calendar/schedule/export/3",
  ],
  [
    NamedEntityTag.SCHEDULE_EVENT_IN_DAY,
    "Schedule Event In Day",
    "/app/workspace/calendar/schedule/event-in-day/3",
  ],
  [
    NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS,
    "Schedule Event Full Days",
    "/app/workspace/calendar/schedule/event-full-days/3",
  ],
  [NamedEntityTag.HABIT, "Habit", "/app/workspace/apps/habits/habits/3"],
  [
    NamedEntityTag.HABIT_STACK,
    "Habit Stack",
    "/app/workspace/apps/habits/stacks/3",
  ],
  [NamedEntityTag.CHORE, "Chore", "/app/workspace/apps/chores/chores/3"],
  [
    NamedEntityTag.CHORE_STACK,
    "Chore Stack",
    "/app/workspace/apps/chores/stacks/3",
  ],
  [NamedEntityTag.BIG_PLAN, "Big Plan", "/app/workspace/apps/big-plans/3"],
  [
    NamedEntityTag.BIG_PLAN_MILESTONE,
    "Big Plan Milestone",
    "/app/workspace/apps/big-plans/4/milestones/3",
  ],
  [NamedEntityTag.JOURNAL, "Journal", "/app/workspace/apps/journals/3"],
  [NamedEntityTag.DIR, "Folder", "/app/workspace/apps/docs/3"],
  [NamedEntityTag.DOC, "Doc", "/app/workspace/apps/docs/no-parent/3"],
  [
    NamedEntityTag.VACATION,
    "Vacation",
    "/app/workspace/apps/vacations/vacation/3",
  ],
  [
    NamedEntityTag.TRAVEL_WISH,
    "Travel Wish",
    "/app/workspace/apps/vacations/wish-list/3",
  ],
  [NamedEntityTag.ASPECT, "Aspect", "/app/workspace/apps/life-plan/aspects/3"],
  [
    NamedEntityTag.CHAPTER,
    "Chapter",
    "/app/workspace/apps/life-plan/chapters/3",
  ],
  [NamedEntityTag.GOAL, "Goal", "/app/workspace/apps/life-plan/goals/3"],
  [
    NamedEntityTag.MILESTONE,
    "Milestone",
    "/app/workspace/apps/life-plan/milestones/3",
  ],
  [NamedEntityTag.VISION, "Vision", "/app/workspace/apps/life-plan/visions/3"],
  [
    NamedEntityTag.SMART_LIST,
    "Smart List",
    "/app/workspace/apps/smart-lists/3",
  ],
  [
    NamedEntityTag.SMART_LIST_ITEM,
    "Smart List Item",
    "/app/workspace/apps/smart-lists/no-parent/3",
  ],
  [NamedEntityTag.METRIC, "Metric", "/app/workspace/apps/metrics/3"],
  [
    NamedEntityTag.METRIC_ENTRY,
    "Metric Entry",
    "/app/workspace/apps/metrics/no-parent/3",
  ],
  [NamedEntityTag.PERSON, "Person", "/app/workspace/apps/prm/persons/3"],
  [
    NamedEntityTag.OCCASION,
    "Occasion",
    "/app/workspace/apps/prm/persons/4/occasions/3",
  ],
  [NamedEntityTag.CIRCLE, "Circle", "/app/workspace/apps/prm/circles/3"],
  [
    NamedEntityTag.SLACK_TASK,
    "Slack Task",
    "/app/workspace/push-integrations/slack-tasks/3",
  ],
  [
    NamedEntityTag.EMAIL_TASK,
    "Email Task",
    "/app/workspace/push-integrations/email-tasks/3",
  ],
];

describe("SearchMatchLink", () => {
  it.each(WHERE)("leads a %s to its page", async (entityTag, kind, href) => {
    renderWithProviders(
      <SearchMatchLink
        today={TODAY}
        match={aSearchMatch({ entity_tag: entityTag })}
      />,
    );

    const link = await screen.findByRole("link");
    expect(link.getAttribute("href")).toBe(href);
    expect(link.textContent).toContain(kind);
    expect(link.textContent).toContain("Walk");
  });

  it("marks what was found, in the name and in the note", async () => {
    renderWithProviders(
      <SearchMatchLink
        today={TODAY}
        match={aSearchMatch(
          {},
          {
            name_snippet: "Morning [found]wal[/found]k",
            note_snippet: "[found]wal[/found]k at dawn",
          },
        )}
      />,
    );

    const found = await screen.findAllByText("wal");
    expect(found.map((element) => element.tagName)).toEqual([
      "STRONG",
      "STRONG",
    ]);
    expect(screen.getByText("Morning")).toBeTruthy();
    expect(screen.getByText("k at dawn")).toBeTruthy();
  });

  it("says when it was last modified, unless told not to", async () => {
    renderWithProviders(
      <>
        <SearchMatchLink today={TODAY} match={aSearchMatch()} />
        <SearchMatchLink
          today={TODAY}
          match={aSearchMatch({
            ref_id: "5" as EntityId,
            name: "Run" as never,
          })}
          hideModifiedTime
        />
      </>,
    );

    expect(await screen.findAllByText("Modified 5d ago")).toHaveLength(1);
  });

  it("says when it was archived", async () => {
    renderWithProviders(
      <SearchMatchLink
        today={TODAY}
        match={aSearchMatch({
          archived: true,
          archived_time: "2026-06-13T09:00:00Z" as Timestamp,
        })}
      />,
    );

    expect(await screen.findByText("Archived 2d ago")).toBeTruthy();
  });

  it("leads nowhere for what was removed", async () => {
    renderWithProviders(
      <>
        <p>page</p>
        <SearchMatchLink today={TODAY} match={aSearchMatch()} removed />
      </>,
    );

    expect(await screen.findByText("Removed Entity")).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });
});
