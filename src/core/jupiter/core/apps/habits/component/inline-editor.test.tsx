import type {
  AspectSummary,
  EntityId,
  Timestamp,
  HabitStack,
  HabitStackName,
} from "@jupiter/webapi-client";
import {
  Eisen,
  HabitRepeatsStrategy,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { HabitInlineEditor } from "#/core/apps/habits/component/inline-editor";
import { aHabitOf, aHabitStack } from "#/core/apps/habits/testing/habit";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof HabitInlineEditor>;

const PATH = "/app/workspace/apps/habits/habits/7";

const ASPECTS = [anAspect("1", "Life", null)] as AspectSummary[];

const STACKS: HabitStack[] = [
  aHabitStack("s1", "Mornings", RecurringTaskPeriod.WEEKLY),
  aHabitStack("s2", "Evenings", RecurringTaskPeriod.DAILY),
];

function show(overrides: Partial<Props> = {}) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <HabitInlineEditor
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
      habit={aHabitOf("7", "Run", RecurringTaskPeriod.WEEKLY)}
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

describe("HabitInlineEditor", () => {
  it("shows the habit's rows in their order, its period fixed, and no Save", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Run",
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
      "repeats",
      "suspended",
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

  it("leaves out the window and repeats of a daily habit", async () => {
    show({ habit: aHabitOf("7", "Run", RecurringTaskPeriod.DAILY) });

    await screen.findByRole("textbox", { name: "Name" });
    expect(row("window")).toBeNull();
    expect(row("repeats")).toBeNull();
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

  it("says beside the period, as text, when the habit is not synced", async () => {
    const { unmount } = show();
    await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByText(/not synced/u)).toBeNull();
    unmount();

    show({
      habit: aHabitOf("7", "Run", RecurringTaskPeriod.WEEKLY, {
        sync_pending_since: "2026-06-02T09:00:00Z" as Timestamp,
      }),
    });

    expect(await screen.findByText("Weekly · not synced")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /not synced/iu })).toBeNull();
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
    expect(options).toEqual(["Mornings Weekly"]);

    await user.click(screen.getByRole("option", { name: /Mornings/ }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "stack", stack: "s1" });
  });

  it("saves the window as one", async () => {
    const { user, posts } = show();

    await user.click(screen.getByRole("combobox", { name: "Due at day" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", { name: "5" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "window",
        actionableFromDay: "",
        actionableFromMonth: "",
        dueAtDay: "5",
        dueAtMonth: "",
      });
  });

  it("saves a skip rule picked", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("skip-rule")).getByRole("button", { name: "Odd" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "skip-rule", skipRule: "odd" });
  });

  it("holds a skip rule that cannot be saved", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("skip-rule")).getByRole("button", { name: "Every" }),
    );
    await expect
      .poll(() => posts.last())
      .toMatchObject({ row: "skip-rule", skipRule: "every 3 0" });
    const [n] = within(row("skip-rule")).getAllByRole("textbox");
    await user.clear(n);

    await expect
      .poll(() => row("skip-rule").getAttribute("data-inline-state"))
      .toBe("held");
    expect(within(row("skip-rule")).getByRole("alert").textContent).toContain(
      "Every needs a number of periods above 0",
    );
  });

  it("repeats it twice once a way of spreading the repeats is picked", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("repeats")).getByRole("button", { name: "Same Time" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "repeats",
        repeatsStrategy: HabitRepeatsStrategy.ALL_SAME,
        repeatsInPeriodCount: "2",
      });
    expect(
      within(row("repeats")).getByRole("spinbutton", { name: "Times a week" }),
    ).toHaveValue(2);
  });

  it("stops repeating it, the count cleared with the way", async () => {
    const { user, posts } = show({
      habit: aHabitOf("7", "Run", RecurringTaskPeriod.WEEKLY, {
        repeats_strategy: HabitRepeatsStrategy.ALL_SAME,
        repeats_in_period_count: 3,
      }),
    });

    await user.click(
      within(row("repeats")).getByRole("button", { name: "None" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "repeats",
        repeatsStrategy: "",
        repeatsInPeriodCount: "",
      });
    expect(within(row("repeats")).queryByRole("spinbutton")).toBeNull();
  });

  it("holds a count of repeats below 2", async () => {
    const { user } = show({
      habit: aHabitOf("7", "Run", RecurringTaskPeriod.WEEKLY, {
        repeats_strategy: HabitRepeatsStrategy.ALL_SAME,
        repeats_in_period_count: 3,
      }),
    });

    const count = within(row("repeats")).getByRole("spinbutton");
    await user.clear(count);
    await user.type(count, "1");

    await expect
      .poll(() => row("repeats").getAttribute("data-inline-state"))
      .toBe("held");
  });

  it("changes nothing for someone who may only read it", async () => {
    show({ inputsEnabled: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(within(row("suspended")).getByRole("switch")).toBeDisabled();
  });

  it("names the stack of a shared habit kept from another workspace", async () => {
    show({
      habit: aHabitOf("7", "Run", RecurringTaskPeriod.WEEKLY, {
        stack_ref_id: "s9" as EntityId,
      }),
      allStacks: [
        ...STACKS,
        aHabitStack(
          "s9",
          "Theirs" as HabitStackName,
          RecurringTaskPeriod.WEEKLY,
        ),
      ],
    });

    expect(within(row("stack")).getByRole("combobox")).toHaveValue("Theirs");
  });
});
