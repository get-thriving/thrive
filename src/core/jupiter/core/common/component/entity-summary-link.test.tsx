import {
  type ADate,
  type EntityName,
  NamedEntityTag,
  type Timestamp,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EntitySummaryLink } from "#/core/common/component/entity-summary-link";
import { aSearchMatch } from "#/core/common/sub/search/testing/search-match";
import { renderWithProviders } from "#/core/testing/render";

const TODAY = "2026-06-15" as ADate;

// Each kind of entity: where its row leads (ref id 3, parent 4), and its label.
const WHERE: Array<[NamedEntityTag, string, string]> = [
  [NamedEntityTag.TODO_TASK, "/app/workspace/apps/todos/3", "Todo Task"],
  [
    NamedEntityTag.WORKING_MEM,
    "/app/workspace/apps/working-mem",
    "Working Mem",
  ],
  [NamedEntityTag.TIME_PLAN, "/app/workspace/apps/time-plans/3", "Time Plan"],
  [
    NamedEntityTag.TIME_PLAN_ACTIVITY,
    "/app/workspace/apps/time-plans/no-parent/3",
    "Time Plan Activity",
  ],
  [
    NamedEntityTag.SCHEDULE_STREAM,
    "/app/workspace/calendar/schedule/stream/3",
    "Schedule Stream",
  ],
  [
    NamedEntityTag.SCHEDULE_EXPORT,
    "/app/workspace/calendar/schedule/export/3",
    "Schedule Export",
  ],
  [
    NamedEntityTag.SCHEDULE_EVENT_IN_DAY,
    "/app/workspace/calendar/schedule/event-in-day/3",
    "Schedule Event In Day",
  ],
  [
    NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS,
    "/app/workspace/calendar/schedule/event-full-days/3",
    "Schedule Event Full Days",
  ],
  [NamedEntityTag.HABIT, "/app/workspace/apps/habits/habits/3", "Habit"],
  [
    NamedEntityTag.HABIT_STACK,
    "/app/workspace/apps/habits/stacks/3",
    "Habit Stack",
  ],
  [NamedEntityTag.CHORE, "/app/workspace/apps/chores/chores/3", "Chore"],
  [
    NamedEntityTag.CHORE_STACK,
    "/app/workspace/apps/chores/stacks/3",
    "Chore Stack",
  ],
  [NamedEntityTag.BIG_PLAN, "/app/workspace/apps/big-plans/3", "Big Plan"],
  [
    NamedEntityTag.BIG_PLAN_MILESTONE,
    "/app/workspace/apps/big-plans/4/milestones/3",
    "Big Plan Milestone",
  ],
  [NamedEntityTag.JOURNAL, "/app/workspace/apps/journals/3", "Journal"],
  [NamedEntityTag.DIR, "/app/workspace/apps/docs/3", "Folder"],
  [NamedEntityTag.DOC, "/app/workspace/apps/docs/no-parent/3", "Doc"],
  [
    NamedEntityTag.VACATION,
    "/app/workspace/apps/vacations/vacation/3",
    "Vacation",
  ],
  [
    NamedEntityTag.TRAVEL_WISH,
    "/app/workspace/apps/vacations/wish-list/3",
    "Travel Wish",
  ],
  [NamedEntityTag.ASPECT, "/app/workspace/apps/life-plan/aspects/3", "Aspect"],
  [
    NamedEntityTag.CHAPTER,
    "/app/workspace/apps/life-plan/chapters/3",
    "Chapter",
  ],
  [NamedEntityTag.GOAL, "/app/workspace/apps/life-plan/goals/3", "Goal"],
  [
    NamedEntityTag.MILESTONE,
    "/app/workspace/apps/life-plan/milestones/3",
    "Milestone",
  ],
  [NamedEntityTag.VISION, "/app/workspace/apps/life-plan/visions/3", "Vision"],
  [
    NamedEntityTag.SMART_LIST,
    "/app/workspace/apps/smart-lists/3",
    "Smart List",
  ],
  [
    NamedEntityTag.SMART_LIST_ITEM,
    "/app/workspace/apps/smart-lists/no-parent/3",
    "Smart List Item",
  ],
  [NamedEntityTag.METRIC, "/app/workspace/apps/metrics/3", "Metric"],
  [
    NamedEntityTag.METRIC_ENTRY,
    "/app/workspace/apps/metrics/no-parent/3",
    "Metric Entry",
  ],
  [NamedEntityTag.PERSON, "/app/workspace/apps/prm/persons/3", "Person"],
  [
    NamedEntityTag.OCCASION,
    "/app/workspace/apps/prm/persons/4/occasions/3",
    "Occasion",
  ],
  [NamedEntityTag.CIRCLE, "/app/workspace/apps/prm/circles/3", "Circle"],
  [
    NamedEntityTag.SLACK_TASK,
    "/app/workspace/push-integrations/slack-tasks/3",
    "Slack Task",
  ],
  [
    NamedEntityTag.EMAIL_TASK,
    "/app/workspace/push-integrations/email-tasks/3",
    "Email Task",
  ],
];

describe("EntitySummaryLink", () => {
  it.each(WHERE)("leads a %s to its page", async (tag, href, label) => {
    renderWithProviders(
      <EntitySummaryLink
        today={TODAY}
        summary={aSearchMatch({ entity_tag: tag }).summary}
      />,
    );

    const link = await screen.findByRole("link");
    expect(link.getAttribute("href")).toBe(href);
    expect(link.textContent).toContain(label);
    expect(link.textContent).toContain("Walk");
  });

  it("lists by name what has no page of its own", async () => {
    renderWithProviders(
      <EntitySummaryLink
        today={TODAY}
        summary={aSearchMatch({ entity_tag: NamedEntityTag.HOME_TAB }).summary}
      />,
    );

    expect(await screen.findByText("Walk")).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });

  it("says what was removed, and leads nowhere", async () => {
    renderWithProviders(
      <EntitySummaryLink
        today={TODAY}
        summary={aSearchMatch().summary}
        removed
      />,
    );

    expect(await screen.findByText("Removed Entity")).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });

  it("bolds what was found, and says when it was archived", async () => {
    renderWithProviders(
      <EntitySummaryLink
        today={TODAY}
        summary={
          aSearchMatch({
            name: "Long [found]walk[/found] home" as EntityName,
            archived: true,
            archived_time: "2026-06-13T09:00:00Z" as Timestamp,
          }).summary
        }
      >
        <span>extra</span>
      </EntitySummaryLink>,
    );

    expect((await screen.findByText("walk")).tagName).toBe("STRONG");
    expect(screen.getByText(/Archived/u)).toBeTruthy();
    expect(screen.queryByText(/Modified/u)).toBeNull();
    expect(screen.getByText("extra")).toBeTruthy();
  });

  it("says when it was last changed, unless asked not to", async () => {
    const { unmount } = renderWithProviders(
      <EntitySummaryLink today={TODAY} summary={aSearchMatch().summary} />,
    );

    expect(await screen.findByText(/Modified/u)).toBeTruthy();
    unmount();
    renderWithProviders(
      <EntitySummaryLink
        today={TODAY}
        summary={aSearchMatch().summary}
        hideModifiedTime
      />,
    );
    await screen.findByText("Walk");
    expect(screen.queryByText(/Modified/u)).toBeNull();
  });
});
