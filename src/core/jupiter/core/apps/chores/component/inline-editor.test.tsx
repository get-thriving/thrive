import type {
  ADate,
  AspectSummary,
  ChoreStack,
  Timestamp,
} from "@jupiter/webapi-client";
import {
  Eisen,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { fireEvent, screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { ChoreInlineEditor } from "#/core/apps/chores/component/inline-editor";
import { aChoreOf, aChoreStack } from "#/core/apps/chores/testing/chore";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof ChoreInlineEditor>;

const PATH = "/app/workspace/apps/chores/chores/7";

const ASPECTS = [anAspect("1", "Life", null)] as AspectSummary[];

const STACKS: ChoreStack[] = [
  aChoreStack("s1", "Sunday", RecurringTaskPeriod.WEEKLY),
  aChoreStack("s2", "Evenings", RecurringTaskPeriod.DAILY),
];

const CHORE = aChoreOf("7", "Sweep", RecurringTaskPeriod.WEEKLY);

function show(overrides: Partial<Props> = {}) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <ChoreInlineEditor
      action={PATH}
      topLevelInfo={makeTopLevelInfo()}
      lifePlan={aLifePlan()}
      allAspects={ASPECTS}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allTags={[]}
      tags={[]}
      allContacts={[]}
      contacts={[]}
      inputsEnabled={true}
      chore={CHORE}
      allStacks={STACKS}
      {...overrides}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

function row(id: string): HTMLElement {
  return document.querySelector<HTMLElement>(`[data-inline-row='${id}']`)!;
}

describe("ChoreInlineEditor", () => {
  it("shows the chore's rows in their order, its period fixed, and no Save", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Sweep",
    );
    expect(
      [...document.querySelectorAll("[data-inline-row]")].map((row) =>
        row.getAttribute("data-inline-row"),
      ),
    ).toEqual([
      "name",
      "stack",
      "key",
      "life-plan",
      "eisen",
      "difficulty",
      "window",
      "skip-rule",
      "calendar",
      "must-do",
      "suspended",
      "dates",
    ]);
    const period = within(
      screen.getByRole("group", { name: "Period" }),
    ).getByRole("button", { name: "Weekly" });
    expect(period).toHaveAttribute("aria-pressed", "true");
    expect(period).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("saves a priority picked, as its row alone", async () => {
    const { user, posts } = show();

    await user.click(document.getElementById("eisen-urgent")!);

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "eisen", eisen: Eisen.URGENT });
    expect(posts.all).toHaveLength(1);
  });

  it("leaves out the window of a daily chore", async () => {
    show({ chore: aChoreOf("7", "Sweep", RecurringTaskPeriod.DAILY) });

    await screen.findByRole("textbox", { name: "Name" });
    expect(row("window")).toBeNull();
  });

  it("leaves out the calendar and life plan when they are off", async () => {
    show({
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([
          WorkspaceFeature.SCHEDULE,
          WorkspaceFeature.LIFE_PLAN,
        ]),
      }),
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(row("calendar")).toBeNull();
    expect(row("life-plan")).toBeNull();
  });

  it("says beside the period, as text, when the chore is not synced", async () => {
    show({
      chore: aChoreOf("7", "Sweep", RecurringTaskPeriod.WEEKLY, {
        sync_pending_since: "2026-06-02T09:00:00Z" as Timestamp,
      }),
    });

    expect(await screen.findByText("Weekly · not synced")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /not synced/iu })).toBeNull();
  });

  it("must be done even in a vacation, once asked", async () => {
    const { user, posts } = show();

    await user.click(within(row("must-do")).getByRole("switch"));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "must-do", mustDo: "true" });
  });

  it("suspends it", async () => {
    const { user, posts } = show();

    await user.click(within(row("suspended")).getByRole("switch"));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "suspended", suspended: "true" });
    expect(within(row("suspended")).getByRole("switch")).toBeChecked();
  });

  it("offers only the stacks of its period", async () => {
    const { user, posts } = show();

    await user.click(within(row("stack")).getByRole("combobox"));
    const options = within(screen.getByRole("listbox"))
      .getAllByRole("option")
      .map((option) => option.textContent);
    expect(options.some((option) => option?.includes("Evenings"))).toBe(false);

    await user.click(screen.getByRole("option", { name: /Sunday/ }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "stack", stack: "s1" });
  });

  it("saves the dates as one, the end with its start", async () => {
    const { posts } = show();

    fireEvent.change(screen.getByLabelText("End at date [optional]"), {
      target: { value: "2026-12-31" },
    });

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "dates",
        startAtDate: "2026-06-01",
        endAtDate: "2026-12-31",
      });
  });

  it("holds an end that does not come after the start", async () => {
    const { posts } = show({
      chore: aChoreOf("7", "Sweep", RecurringTaskPeriod.WEEKLY, {
        start_at_date: "2026-06-10" as ADate,
      }),
    });

    fireEvent.change(screen.getByLabelText("End at date [optional]"), {
      target: { value: "2026-06-10" },
    });

    await expect
      .poll(() => row("dates").getAttribute("data-inline-state"))
      .toBe("held");
    expect(within(row("dates")).getByRole("alert").textContent).toContain(
      "The end must come after the start",
    );
    expect(posts.all).toHaveLength(0);
  });

  it("changes nothing for someone who may only read it", async () => {
    show({ inputsEnabled: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(within(row("must-do")).getByRole("switch")).toBeDisabled();
    expect(screen.getByLabelText("Start at date")).toBeDisabled();
  });
});
