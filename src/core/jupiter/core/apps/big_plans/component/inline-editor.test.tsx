import type { ADate, AspectSummary, EntityId } from "@jupiter/webapi-client";
import { BigPlanStatus, Eisen, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { BigPlanInlineEditor } from "#/core/apps/big_plans/component/inline-editor";
import {
  aBigPlan,
  aBigPlanMilestone,
  aBigPlanSummary,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof BigPlanInlineEditor>;

const PATH = "/app/workspace/apps/big-plans/3";

const ASPECTS = [
  anAspect("1", "Life", null),
  anAspect("2", "Health", "1"),
] as AspectSummary[];

const OTHER = aBigPlan("8", "Learn to swim");

function show(overrides: Partial<Props> = {}) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <BigPlanInlineEditor
      action={PATH}
      topLevelInfo={makeTopLevelInfo()}
      lifePlan={aLifePlan()}
      allAspects={ASPECTS}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      allBigPlans={[aBigPlanSummary(OTHER)]}
      allTags={[]}
      tags={[]}
      allContacts={[]}
      contacts={[]}
      inputsEnabled={true}
      bigPlan={aBigPlan("3", "Run a marathon", {
        aspect_ref_id: "2" as EntityId,
        actionable_date: "2026-06-01" as ADate,
        due_date: "2026-09-01" as ADate,
      })}
      bigPlanInfo={{
        aspect: anAspect("2", "Health", "1") as never,
        chapter: null as never,
        goal: null as never,
        milestones: [aBigPlanMilestone("m1", "Half way", "3", "2026-08-01")],
        stats: someBigPlanStats("3", 1, 0),
      }}
      {...overrides}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

function rows(): string[] {
  return [...document.querySelectorAll("[data-inline-row]")].map((row) =>
    row.getAttribute("data-inline-row")!,
  );
}

function row(id: string): HTMLElement {
  return document.querySelector<HTMLElement>(`[data-inline-row='${id}']`)!;
}

describe("BigPlanInlineEditor", () => {
  it("shows the big plan, with no Save", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Run a marathon",
    );
    expect(rows()).toEqual([
      "name",
      "key",
      "status",
      "life-plan",
      "dependencies",
      "eisen",
      "difficulty",
      "dates",
      "calendar",
    ]);
    expect(
      within(row("status")).getByText("Status · Not Started"),
    ).toBeTruthy();
    expect(
      within(row("status"))
        .getAllByRole("button")
        .map((button) => button.textContent),
    ).toEqual(["Mark Done", "Mark Not Done", "Start", "Block"]);
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("saves the name on Enter, as its row alone", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Run two marathons{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Run two marathons" });
    expect(posts.all).toHaveLength(1);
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

  it("starts it from the status row, then offers what comes after", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("status")).getByRole("button", { name: "Start" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "status",
        status: BigPlanStatus.IN_PROGRESS,
      });
    expect(
      within(row("status"))
        .getAllByRole("button")
        .map((button) => button.textContent),
    ).toEqual(["Mark Done", "Mark Not Done", "Block", "Stop"]);
  });

  it("saves a priority picked, as its row alone", async () => {
    const { user, posts } = show();

    await user.click(document.getElementById("eisen-urgent")!);

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "eisen", eisen: Eisen.URGENT });
  });

  it("makes it depend on another big plan", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("dependencies")).getByRole("combobox", {
        name: "Depends On",
      }),
    );
    await user.click(
      await screen.findByRole("option", { name: /Learn to swim/u }),
    );

    await expect
      .poll(() => posts.last(), { timeout: 3000 })
      .toEqual({ intent: "row", row: "dependencies", dependencyRefIds: "8" });
  });

  it("leaves out the life plan and the calendar when they are off", async () => {
    show({
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([
          WorkspaceFeature.LIFE_PLAN,
          WorkspaceFeature.SCHEDULE,
        ]),
      }),
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(row("life-plan")).toBeNull();
    expect(row("calendar")).toBeNull();
  });

  it("changes nothing for someone who may only read it", async () => {
    show({ inputsEnabled: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(
      within(row("status")).getByRole("button", { name: "Start" }),
    ).toBeDisabled();
  });
});
