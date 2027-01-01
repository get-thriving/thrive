import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import {
  aChapter,
  aGoal,
  aLifePlan,
  aMilestone,
  anAspect,
} from "#/core/apps/life_plan/testing/life-plan";
import {
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import * as page from "#/core/apps/life_plan/routes/life-plan";
import { makeIntent } from "#/core/infra/intent";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan";

describe("the life plan page's loader", () => {
  it("loads the vision and every part of the life plan", async () => {
    withSummaries([], { life_plan: { ref_id: "lp" } });
    apiClient.lifePlan.visionLoadActive.mockResolvedValue({
      vision: { ref_id: "v" },
      note: { ref_id: "n" },
    } as never);
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [{ initiative: { ref_id: "i" } }],
    } as never);
    for (const [method, key] of [
      ["aspectFind", "a"],
      ["chapterFind", "c"],
      ["goalFind", "g"],
      ["milestoneFind", "m"],
    ] as const) {
      apiClient.lifePlan[method].mockResolvedValue({
        entries: [{ ref_id: key }],
      } as never);
    }

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      lifePlan: { ref_id: "lp" },
      activeVision: { ref_id: "v" },
      activeVisionNote: { ref_id: "n" },
      aspects: [{ ref_id: "a" }],
      chapters: [{ ref_id: "c" }],
      goals: [{ ref_id: "g" }],
      milestones: [{ ref_id: "m" }],
      initiatives: [{ initiative: { ref_id: "i" } }],
    });
  });
});

describe("the life plan page's action", () => {
  it("puts an aspect's children in a new order", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        intent: makeIntent("reorder", {
          refId: "1",
          newOrderOfChildAspects: ["3", "2"],
        }),
      },
      calls: "lifePlan.aspectReorderChildren",
      with: { ref_id: "1", new_order_of_child_aspects: ["3", "2"] },
      to: PATH,
    });
  });

  it("does not reorder without the order", async () => {
    await expect(
      page.action(
        actionArgs(PATH, { intent: makeIntent("reorder", { refId: "1" }) }),
      ),
    ).rejects.toMatchObject({ status: 400 });
    expect(apiClient.lifePlan.aspectReorderChildren).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.lifePlan.aspectReorderChildren.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Not a child")),
    );

    expect(
      await page.action(
        actionArgs(PATH, {
          intent: makeIntent("reorder", {
            refId: "1",
            newOrderOfChildAspects: ["2"],
          }),
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the life plan page, shown", () => {
  const LIFE = anAspect("1", "Life", null, ["2", "3"]);
  const HEALTH = anAspect("2", "Health", "1");
  const WORK = anAspect("3", "Work", "1");

  function show(
    loaded: {
      milestones?: object[];
      chapters?: object[];
      goals?: object[];
      initiatives?: object[];
    } = {},
    phone = false,
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      phone,
      loaderData: {
        lifePlan: aLifePlan(),
        activeVision: undefined,
        activeVisionNote: undefined,
        aspects: [LIFE, HEALTH, WORK].map((aspect) => ({ aspect, tags: [] })),
        chapters: loaded.chapters ?? [],
        goals: loaded.goals ?? [],
        milestones: loaded.milestones ?? [],
        initiatives: loaded.initiatives ?? [],
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("shows the aspects, their chapters and goals, and the milestones", async () => {
    show({
      milestones: [
        {
          milestone: aMilestone("m", "First race", "2", "2020-05-01"),
          tags: [],
        },
      ],
      chapters: [
        {
          chapter: aChapter(
            "c1",
            "Running years",
            "2",
            "absolute-year 2015",
            "milestone m",
          ),
          tags: [],
        },
        {
          chapter: aChapter(
            "c2",
            "Coaching",
            "2",
            "milestone m",
            "absolute-year 2040",
          ),
          tags: [],
        },
      ],
      goals: [
        { goal: aGoal("g1", "Run far", "2"), tags: [] },
        { goal: aGoal("g2", "A marathon", "2", "g1"), tags: [] },
        { goal: aGoal("g3", "Under four hours", "2", "g2"), tags: [] },
      ],
    });

    expect(await screen.findByText("⭐ Health")).toBeTruthy();
    expect(screen.getByText("⭐ Life")).toBeTruthy();
    expect(screen.getByText(/Running years/u)).toBeTruthy();
    expect(screen.getByText(/Coaching/u)).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /First race/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/life-plan/milestones/m");
    for (const goal of ["Run far", "A marathon", "Under four hours"]) {
      expect(screen.getByText(`🎯 ${goal}`)).toBeTruthy();
    }
    expect(screen.getByText("lived so far")).toBeTruthy();
    expect(screen.getByText("1990")).toBeTruthy();
    expect(screen.getByText("2000 (10s)")).toBeTruthy();
  });

  it("shows the initiatives under their goal, or their aspect without one", async () => {
    const found = (refId: string, name: string, goal: string | null) =>
      anInitiativeFound(
        anInitiative(refId, name, { aspect_ref_id: "2", goal_ref_id: goal }),
      );
    show({
      goals: [
        { goal: aGoal("g1", "Run far", "2"), tags: [] },
        { goal: aGoal("g2", "A marathon", "2", "g1"), tags: [] },
      ],
      initiatives: [
        found("1", "No sofa", null),
        found("2", "Race", "g2"),
        found("3", "Shape", "g1"),
      ],
    });

    await screen.findByText("🎯 Run far");
    expect(
      screen
        .getAllByText(/^(🎯|🧭|⭐)/u)
        .map((it) => it.textContent)
        .slice(1, 7),
    ).toEqual([
      "⭐ Health",
      "🎯 Run far",
      "🧭 Shape",
      "🎯 A marathon",
      "🧭 Race",
      "🧭 No sofa",
    ]);
    expect(screen.getByRole("link", { name: "New Initiative" })).toBeTruthy();
  });

  it("asks for milestones when there are none", async () => {
    show();

    expect(
      await screen.findByText("You need to create some milestones"),
    ).toBeTruthy();
    expect(
      screen
        .getByRole("link", { name: "Create New Milestone" })
        .getAttribute("href"),
    ).toBe("/app/workspace/apps/life-plan/milestones/new");
  });

  it("highlights a milestone while the pointer is on it", async () => {
    show({
      milestones: [
        {
          milestone: aMilestone("m", "First race", "2", "2020-05-01"),
          tags: [],
        },
      ],
    });

    const link = await screen.findByRole("link", { name: /First race/u });
    const plain = link.className;
    fireEvent.mouseEnter(link);
    const highlighted = link.className;
    fireEvent.mouseLeave(link);

    expect(highlighted).not.toBe(plain);
    expect(link.className).toBe(plain);
  });

  it.each([
    ["Health", "down", ["3", "2"]],
    ["Work", "up", ["3", "2"]],
  ])("moves %s %s among its siblings", async (name, way, order) => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: `Move ${name} ${way}` }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: makeIntent("reorder", {
          refId: "1",
          newOrderOfChildAspects: order,
        }),
      });
  });

  it("does not move the root aspect", async () => {
    show();

    await screen.findByText("⭐ Life");
    expect(screen.queryByRole("button", { name: /Move Life/u })).toBeNull();
  });

  it("leaves the milestones and the counts out on a phone", async () => {
    show({}, true);

    expect(await screen.findByText("⭐ Health")).toBeTruthy();
    expect(screen.queryByText("You need to create some milestones")).toBeNull();
    expect(screen.queryByText("lived so far")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the life plan! Please try again!",
  });
});
