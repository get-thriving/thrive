import type { AspectSummary } from "@jupiter/webapi-client";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { ChoreStackInlineEditor } from "#/core/apps/chores/component/stack-inline-editor";
import { aChoreOf, aChoreStack } from "#/core/apps/chores/testing/chore";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof ChoreStackInlineEditor>;

const PATH = "/app/workspace/apps/chores/stacks/s1";

const ASPECTS = [anAspect("1", "Life", null)] as AspectSummary[];

const SWEEP = aChoreOf("1", "Sweep", RecurringTaskPeriod.WEEKLY);
const MOP = aChoreOf("2", "Mop", RecurringTaskPeriod.WEEKLY);
const DUST = aChoreOf("3", "Dust", RecurringTaskPeriod.DAILY);

function show(overrides: Partial<Props> = {}) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <ChoreStackInlineEditor
      action={PATH}
      topLevelInfo={makeTopLevelInfo()}
      lifePlan={aLifePlan()}
      allAspects={ASPECTS}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allChores={[SWEEP, MOP, DUST]}
      chores={[SWEEP]}
      allTags={[]}
      tags={[]}
      allContacts={[]}
      contacts={[]}
      inputsEnabled={true}
      choreStack={aChoreStack("s1", "Saturday", RecurringTaskPeriod.WEEKLY)}
      {...overrides}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

function row(id: string): HTMLElement {
  return document.querySelector<HTMLElement>(`[data-inline-row='${id}']`)!;
}

describe("ChoreStackInlineEditor", () => {
  it("shows the stack's rows in their order, its period fixed, and no Save", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Saturday",
    );
    expect(
      [...document.querySelectorAll("[data-inline-row]")].map((row) =>
        row.getAttribute("data-inline-row"),
      ),
    ).toEqual(["name", "members", "life-plan"]);
    // A stack keeps its period: the box shows it and cannot change it.
    expect(screen.getAllByText("Weekly").length).toBeGreaterThan(0);
    expect(document.querySelector("input[name='period']")).toHaveValue(
      RecurringTaskPeriod.WEEKLY,
    );
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("saves the name on Enter, as its row alone", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Sunday{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Sunday" });
    expect(posts.all).toHaveLength(1);
  });

  it("adds a chore of its period, the ones it has kept", async () => {
    const { user, posts } = show();

    await user.click(within(row("members")).getByRole("combobox"));
    const options = within(screen.getByRole("listbox"))
      .getAllByRole("option")
      .map((option) => option.textContent);
    expect(options.some((option) => option?.includes("Dust"))).toBe(false);
    await user.click(screen.getByRole("option", { name: /Mop/u }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "members", members: "1,2" });
  });

  it("holds an empty name", async () => {
    const { user, posts } = show();

    await user.clear(await screen.findByRole("textbox", { name: "Name" }));
    await user.keyboard("{Enter}");

    await expect
      .poll(() => row("name").getAttribute("data-inline-state"))
      .toBe("held");
    expect(posts.all).toHaveLength(0);
  });

  it("leaves out the life plan when it is off", async () => {
    show({
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([WorkspaceFeature.LIFE_PLAN]),
      }),
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(row("life-plan")).toBeNull();
  });

  it("changes nothing for someone who may only read it", async () => {
    show({ inputsEnabled: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(within(row("members")).getByRole("combobox")).toBeDisabled();
  });
});
