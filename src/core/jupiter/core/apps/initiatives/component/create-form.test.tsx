import type { AspectSummary } from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { InitiativeCreateFormData } from "#/core/apps/initiatives/component/create-form";
import { InitiativeCreateForm } from "#/core/apps/initiatives/component/create-form";
import {
  aChapter,
  aGoal,
  aLifePlan,
  anAspect,
} from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const ROOT = anAspect("1", "Life", null) as AspectSummary;

function show(
  data: Partial<InitiativeCreateFormData> = {},
  closed: WorkspaceFeature[] = [],
) {
  const topLevelInfo = makeTopLevelInfo({ workspace: aWorkspace(closed) });
  return renderWithProviders(
    <InitiativeCreateForm
      topLevelInfo={topLevelInfo}
      inputsEnabled={true}
      actionResult={undefined}
      place={null}
      rootAspect={ROOT}
      lifePlan={aLifePlan()}
      allAspects={[ROOT]}
      allChapters={[]}
      allGoals={[]}
      allMilestones={[]}
      {...data}
    />,
    { topLevelInfo },
  );
}

const field = (name: string) =>
  document.querySelector<HTMLInputElement>(`input[name='${name}']`)?.value;

describe("InitiativeCreateForm", () => {
  it("goes from this month to the end of the year, under the root aspect", async () => {
    show();

    expect(await screen.findByLabelText("Name")).toHaveFocus();
    expect(field("startDate")).toBe("2026-06");
    expect(field("endDate")).toBe("2026-12");
    expect(field("aspect")).toBe("1");
  });

  it("goes where it was asked for from", async () => {
    show({
      place: { aspectRefId: "2", chapterRefId: "3", goalRefId: "4" },
      allAspects: [ROOT, anAspect("2", "Health", "1")],
      allChapters: [
        aChapter(
          "3",
          "The fit years",
          "2",
          "absolute-year 2020",
          "absolute-year 2030",
        ),
      ],
      allGoals: [aGoal("4", "Run far", "2")],
    });

    await screen.findByLabelText("Name");
    expect(field("aspect")).toBe("2");
    expect(field("chapter")).toBe("3");
    expect(field("goal")).toBe("4");
  });

  it("can't be made with an end before the start", async () => {
    const { user } = show();

    await user.click(
      await screen.findByRole("button", { name: "Ends: Dec 2026" }),
    );
    await user.click(await screen.findByRole("button", { name: "Q1 2026" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "It would end before it starts",
    );
    expect(screen.getByRole("button", { name: "Create" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Starts: Jun 2026" }));
    await user.click(await screen.findByRole("button", { name: "Feb 2026" }));
    await expect.poll(() => screen.queryByRole("alert")).toBeNull();
    expect(screen.getByRole("button", { name: "Create" })).toBeEnabled();
  });

  it("has no aspect without a life plan", async () => {
    show({}, [WorkspaceFeature.LIFE_PLAN]);

    await screen.findByLabelText("Name");
    expect(field("aspect")).toBeUndefined();
  });

  it("does without what there is none of", async () => {
    show({
      rootAspect: null,
      allAspects: null,
      allChapters: null,
      allGoals: null,
      allMilestones: null,
    });

    await screen.findByLabelText("Name");
    expect(field("aspect")).toBe("");
  });
});
