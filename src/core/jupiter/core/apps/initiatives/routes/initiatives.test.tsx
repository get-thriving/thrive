import type { AspectSummary } from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import * as page from "#/core/apps/initiatives/routes/initiatives";
import {
  aWeightEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import { aGoal, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import { apiClient } from "#/core/testing/fake-api-client";
import { renderRoute } from "#/core/testing/render";
import { loaderArgs } from "#/core/testing/route-args";
import { noTagsOrContacts, withSummaries } from "#/core/testing/route-cases";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/initiatives";

const HOME = aTag("t1", "home");
const ENTRIES = [
  anInitiativeFound(anInitiative("1", "Health", { aspect_ref_id: "2" }), {
    goal: aGoal("7", "Live long", "2") as never,
    measures: [aWeightEntry()],
  }),
  anInitiativeFound(anInitiative("2", "New house"), { tags: [HOME] as never }),
];

function show(
  options: { entries?: unknown[]; query?: string; phone?: boolean } = {},
  closed: WorkspaceFeature[] = [],
) {
  return renderRoute(page, {
    path: `${PATH}${options.query ?? ""}`,
    pattern: PATH,
    loaderData: {
      entries: options.entries ?? ENTRIES,
      allAspects: [
        anAspect("1", "Life", null),
        anAspect("2", "Body", "1"),
      ] as AspectSummary[],
      allTags: [HOME],
      allContacts: [{ ref_id: "c1", name: "Ana" }],
    },
    phone: options.phone,
    topLevelInfo: makeTopLevelInfo({ workspace: aWorkspace(closed) }),
  });
}

const names = () =>
  screen
    .queryAllByRole("link", { name: /Health|New house/u })
    .map((it) => (it.textContent!.includes("Health") ? "Health" : "New house"));

describe("the initiatives page's loader", () => {
  it("loads the initiatives, with how their targets are going", async () => {
    withSummaries([], { aspects: null });
    noTagsOrContacts();
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: ENTRIES,
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      entries: ENTRIES,
      allAspects: [],
      allTags: [],
      allContacts: [],
    });
    expect(apiClient.initiatives.initiativeFind).toHaveBeenCalledWith(
      expect.objectContaining({
        allow_archived: false,
        include_measures: true,
      }),
    );
  });
});

describe("the initiatives page", () => {
  it.each([false, true])(
    "has them on a timeline by aspect (phone: %s)",
    async (phone) => {
      show({ phone });

      expect(await screen.findByText("today")).toBeTruthy();
      expect(screen.getByText("Life")).toBeTruthy();
      expect(screen.getByText(/Body$/u)).toBeTruthy();
      expect(names()).toEqual(["New house", "Health"]);
    },
  );

  it("has them by goal, those without one last", async () => {
    show({ query: "?initiatives[view]=timeline-by-goal" });

    expect(await screen.findByText("Live long")).toBeTruthy();
    expect(screen.getByText("No Goal")).toBeTruthy();
    expect(names()).toEqual(["Health", "New house"]);
  });

  it("has them by goal in the order of their names", async () => {
    const other = anInitiativeFound(anInitiative("3", "Another"), {
      goal: aGoal("8", "Be kind", "1") as never,
    });
    show({
      entries: [...ENTRIES, other],
      query: "?initiatives[view]=timeline-by-goal",
    });

    const first = await screen.findByText("Be kind");
    expect(
      first.compareDocumentPosition(screen.getByText("Live long")) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it("has them in a plain list, with no timeline", async () => {
    show({ query: "?initiatives[view]=list" });

    await screen.findByRole("link", { name: /Health/u });
    expect(names()).toEqual(["Health", "New house"]);
    expect(screen.queryByText("today")).toBeNull();
    expect(screen.queryByText("Life")).toBeNull();
  });

  it("has them on one timeline without a life plan", async () => {
    show({}, [WorkspaceFeature.LIFE_PLAN]);

    expect(await screen.findByText("today")).toBeTruthy();
    expect(screen.queryByText("Life")).toBeNull();
    expect(names()).toEqual(["Health", "New house"]);
  });

  it("has only those with a tag, when one is picked", async () => {
    show({ query: "?initiatives[tags]=t1" });

    await screen.findByRole("link", { name: /New house/u });
    expect(names()).toEqual(["New house"]);
  });

  it("offers to make the first", async () => {
    show({ entries: [] });

    expect(await screen.findByText("You Have To Start Somewhere")).toBeTruthy();
    expect(screen.queryByText("today")).toBeNull();
  });

  it("can be looked at in other ways", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "View" }));
    await user.click(await screen.findByRole("option", { name: "List" }));
    await expect.poll(() => screen.queryByText("today")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the initiatives! Please try again!",
  });
});
