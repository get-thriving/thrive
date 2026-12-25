import {
  type EntityId,
  JournalSource,
  RecurringTaskPeriod,
  type Tag,
  type UserLight,
  UserFeature,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { JournalStack } from "#/core/apps/journals/component/stack";
import {
  aJournal,
  someJournalStats,
} from "#/core/apps/journals/testing/journal";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aUser } from "#/core/users/testing/user";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const BOB = { ref_id: "2", name: "Bob" } as UserLight;

describe("JournalStack", () => {
  it("lists each journal, with what its period came to", async () => {
    renderWithProviders(
      <JournalStack
        topLevelInfo={makeTopLevelInfo()}
        journals={[
          aJournal("1"),
          aJournal("2", {
            source: JournalSource.GENERATED,
            period: RecurringTaskPeriod.DAILY,
          }),
        ]}
        journalStatsByJournalRefId={
          new Map([["1" as EntityId, someJournalStats(4, 1, 30)]])
        }
        journalTagsByJournalRefId={
          new Map([["1" as EntityId, [{ ref_id: "9", name: "Health" } as Tag]]])
        }
        journalOwnersByJournalRefId={new Map([["2" as EntityId, BOB]])}
      />,
    );

    const first = await screen.findByRole("link", { name: /Journal 1/u });
    expect(first.getAttribute("href")).toBe("/app/workspace/apps/journals/1");
    expect(first.textContent).toContain("30 points from 4 tasks done");
    expect(first.textContent).toContain("and 1 big plans done");
    expect(first.textContent).toContain("Health");
    expect(first.textContent).toContain("Weekly");
    // A journal with no stats yet says nothing of tasks done.
    const second = screen.getByRole("link", { name: /Journal 2/u });
    expect(second.textContent).not.toContain("tasks done");
    expect(second.textContent).toContain("Generated");
    expect(screen.getByText("From @Bob")).toBeTruthy();
  });

  it("leaves out points and big plans that are off", async () => {
    renderWithProviders(
      <JournalStack
        topLevelInfo={makeTopLevelInfo({
          user: aUser({
            feature_flags: {
              ...aUser().feature_flags,
              [UserFeature.GAMIFICATION]: false,
            },
          }),
          workspace: aWorkspace([WorkspaceFeature.BIG_PLANS]),
        })}
        journals={[aJournal("1")]}
        journalStatsByJournalRefId={
          new Map([["1" as EntityId, someJournalStats(4, 1, 30)]])
        }
      />,
    );

    const link = await screen.findByRole("link", { name: /Journal 1/u });
    expect(link.textContent).toContain("4 tasks done");
    expect(link.textContent).not.toContain("points");
    expect(link.textContent).not.toContain("big plans");
  });

  it.each([
    RecurringTaskPeriod.DAILY,
    RecurringTaskPeriod.MONTHLY,
    RecurringTaskPeriod.QUARTERLY,
    RecurringTaskPeriod.YEARLY,
  ])("counts the points of a %s journal", async (period) => {
    renderWithProviders(
      <JournalStack
        topLevelInfo={makeTopLevelInfo()}
        journals={[aJournal("1", { period })]}
        journalStatsByJournalRefId={
          new Map([["1" as EntityId, someJournalStats(2, 0, 12)]])
        }
      />,
    );

    expect((await screen.findByRole("link")).textContent).toContain(
      "12 points from 2 tasks done",
    );
  });

  it("gives no points when there is no score", async () => {
    renderWithProviders(
      <JournalStack
        topLevelInfo={makeTopLevelInfo()}
        journals={[aJournal("1")]}
        journalStatsByJournalRefId={
          new Map([["1" as EntityId, someJournalStats(2, 0)]])
        }
        allowSwipe
        allowMarkNotDone
        onMarkNotDone={vi.fn()}
      />,
    );

    expect((await screen.findByRole("link")).textContent).not.toContain(
      "points",
    );
  });
});
