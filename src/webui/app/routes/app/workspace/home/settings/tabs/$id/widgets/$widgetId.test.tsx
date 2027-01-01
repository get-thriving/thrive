import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";
import {
  WidgetDimension,
  WidgetType,
  WorkspaceFeature,
  KeyHabitsStreaksHomeWidgetProperties,
} from "@jupiter/webapi-client";
import { aWorkspace } from "@jupiter/core/workspaces/testing/workspace";
import { aHabit } from "@jupiter/core/apps/habits/testing/habit";
import {
  aBigScreenTab,
  aWidget,
  widgetConstraintsOf,
} from "@jupiter/core/home/testing/home-tab";

import * as page from "~/routes/app/workspace/home/settings/tabs/$id/widgets/$widgetId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/home/settings/tabs/t/widgets/w";
const PARAMS = { id: "t", widgetId: "w" };

function withWidget(theType: WidgetType, closed: WorkspaceFeature[] = []) {
  apiClient.home.homeConfigLoad.mockResolvedValue({
    widget_constraints: { c: 1 },
  } as never);
  apiClient.home.homeTabLoad.mockResolvedValue({
    tab: { ref_id: "t" },
    widgets: [],
  } as never);
  apiClient.home.homeWidgetLoad.mockResolvedValue({
    widget: { ref_id: "w", the_type: theType },
  } as never);
  apiClient.application.getSummaries.mockResolvedValue({
    workspace: aWorkspace(closed),
  } as never);
}

describe("a widget of a home tab", () => {
  it("loads one with nothing to set, without the habits or the big plans", async () => {
    withWidget(WidgetType.MOTD);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      widget: { ref_id: "w", the_type: WidgetType.MOTD },
      widgetConstraints: { c: 1 },
      tab: { ref_id: "t" },
      widgets: [],
      allHabits: [],
      allBigPlans: [],
      allInitiatives: [],
      propertiesUnavailableMessage: null,
    });
    expect(apiClient.application.getSummaries).not.toHaveBeenCalled();
  });

  it("loads the habits a key habits widget may show", async () => {
    withWidget(WidgetType.KEY_HABITS_STREAKS);
    apiClient.habits.habitFind.mockResolvedValue({
      entries: [{ habit: { ref_id: "h" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      allHabits: [{ ref_id: "h" }],
      propertiesUnavailableMessage: null,
    });
  });

  it("loads the big plans a key big plans widget may show", async () => {
    withWidget(WidgetType.KEY_BIG_PLANS_PROGRESS);
    apiClient.bigPlans.bigPlanFind.mockResolvedValue({
      entries: [{ big_plan: { ref_id: "b" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      allBigPlans: [{ ref_id: "b" }],
      propertiesUnavailableMessage: null,
    });
  });

  it("loads the initiatives an initiative widget may show", async () => {
    withWidget(WidgetType.INITIATIVE);
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [{ initiative: { ref_id: "i" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      allInitiatives: [{ ref_id: "i" }],
      propertiesUnavailableMessage: null,
    });
  });

  it.each([
    [WidgetType.KEY_HABITS_STREAKS, /habits feature is not enabled/],
    [WidgetType.KEY_BIG_PLANS_PROGRESS, /big plans feature is not enabled/],
    [WidgetType.INITIATIVE, /initiatives feature is not enabled/],
  ])(
    "says why a %s widget cannot be set with its feature off",
    async (theType, message) => {
      withWidget(theType, [
        WorkspaceFeature.HABITS,
        WorkspaceFeature.BIG_PLANS,
        WorkspaceFeature.INITIATIVES,
      ]);

      const result = await page.loader(loaderArgs(PATH, PARAMS));

      expect(result?.propertiesUnavailableMessage).toMatch(message);
      expect(apiClient.habits.habitFind).not.toHaveBeenCalled();
      expect(apiClient.bigPlans.bigPlanFind).not.toHaveBeenCalled();
      expect(apiClient.initiatives.initiativeFind).not.toHaveBeenCalled();
    },
  );

  it("moves and resizes it, as its one row, and stays", async () => {
    apiClient.home.homeWidgetMoveAndResize.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(
        PATH,
        {
          intent: "row",
          row: "geometry",
          widgetRow: "1",
          widgetCol: "2",
          widgetDimension: WidgetDimension.DIM_2X1,
        },
        PARAMS,
      ),
    );

    expect(apiClient.home.homeWidgetMoveAndResize).toHaveBeenCalledWith({
      ref_id: "w",
      row: 1,
      col: 2,
      dimension: WidgetDimension.DIM_2X1,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.home.homeWidgetMoveAndResize.mockRejectedValue(
      makeApiError(422, validationErrorBody("row", "Taken")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          {
            intent: "row",
            row: "geometry",
            widgetRow: "0",
            widgetCol: "0",
            widgetDimension: WidgetDimension.DIM_1X1,
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("sets the habits it shows", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "row",
        row: "properties",
        propertiesKind: "key-habits-streaks",
        habitRefIds: "h1, h2,h1",
      },
      calls: "home.homeWidgetUpdateProperties",
      with: {
        ref_id: "w",
        properties: { kind: "key-habits-streaks", habit_ref_ids: ["h1", "h2"] },
      },
      to: null,
    });
  });

  it("sets the big plans it shows", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "row",
        row: "properties",
        propertiesKind: "key-big-plans-progress",
        bigPlanRefIds: "b1",
      },
      calls: "home.homeWidgetUpdateProperties",
      with: {
        ref_id: "w",
        properties: {
          kind: "key-big-plans-progress",
          big_plan_ref_ids: ["b1"],
        },
      },
      to: null,
    });
  });

  it("sets the initiative it shows", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "row",
        row: "properties",
        propertiesKind: "initiative",
        initiativeRefId: "i1",
      },
      calls: "home.homeWidgetUpdateProperties",
      with: {
        ref_id: "w",
        properties: { kind: "initiative", initiative_ref_id: "i1" },
      },
      to: null,
    });
  });

  it.each([
    ["archive", "home.homeWidgetArchive"],
    ["remove", "home.homeWidgetRemove"],
  ])("does %s and goes back to the tab", async (intent, calls) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls,
      with: { ref_id: "w" },
      to: "/app/workspace/home/settings/tabs/t",
    });
  });
});

describe("a widget of a home tab, shown", () => {
  const PATTERN = "/app/workspace/home/settings/tabs/:id/widgets/:widgetId";
  const CONSTRAINTS = widgetConstraintsOf({
    [WidgetType.MOTD]: {
      big: [WidgetDimension.DIM_1X1],
      small: [WidgetDimension.DIM_1X1],
    },
    [WidgetType.KEY_HABITS_STREAKS]: {
      big: [WidgetDimension.DIM_1X1],
      small: [WidgetDimension.DIM_1X1],
    },
  });
  const STREAKS = {
    ...aWidget("w", WidgetType.KEY_HABITS_STREAKS, WidgetDimension.DIM_1X1),
    properties: {
      kind: KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
      habit_ref_ids: ["5"],
    },
  };

  function show(
    widget: unknown,
    data: Record<string, unknown> = {},
    query = "",
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: `${PATH}${query}`,
      pattern: PATTERN,
      loaderData: {
        widget,
        widgetConstraints: CONSTRAINTS,
        tab: aBigScreenTab("t", [
          ["w", null],
          [null, null],
        ]),
        widgets: [widget],
        allHabits: [aHabit("5", "Run")],
        allBigPlans: [],
        allInitiatives: [],
        propertiesUnavailableMessage: null,
        ...data,
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("moves a widget to where it was asked to go, with no Save", async () => {
    const { posts } = show(
      aWidget("w", WidgetType.MOTD, WidgetDimension.DIM_1X1),
      {},
      "?action=move&row=1&col=1",
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "geometry",
        widgetRow: "1",
        widgetCol: "1",
        widgetDimension: WidgetDimension.DIM_1X1,
      });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Update" })).toBeNull();
    expect(screen.queryByText("Widget Properties")).toBeNull();
  });

  it("moves nothing when it is shown where it is", async () => {
    const { posts } = show(
      aWidget("w", WidgetType.MOTD, WidgetDimension.DIM_1X1),
    );

    expect(await screen.findByText("Placement")).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("sets what a key habits widget shows", async () => {
    const { posts, user } = show(STREAKS);

    expect(
      await screen.findByRole("button", { name: "Remove Run" }),
    ).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Update" })).toBeNull();
    // Taking a habit off saves the list at once.
    await user.click(screen.getByRole("button", { name: "Remove Run" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "properties",
        propertiesKind:
          KeyHabitsStreaksHomeWidgetProperties.kind.KEY_HABITS_STREAKS,
        habitRefIds: "",
      });
  });

  it("says why a widget cannot be set", async () => {
    show(STREAKS, {
      propertiesUnavailableMessage: "The habits feature is not enabled",
    });

    expect(
      await screen.findByText("The habits feature is not enabled"),
    ).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Update" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find the widget!",
    error: "There was an error managing the widget! Please try again!",
  });
});
