import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { WidgetDimension, WidgetType } from "@jupiter/webapi-client";
import {
  aBigScreenTab,
  widgetConstraintsOf,
} from "@jupiter/core/home/testing/home-tab";

import * as page from "~/routes/app/workspace/home/settings/tabs/$id/widgets/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/home/settings/tabs/t/widgets/new";
const PARAMS = { id: "t" };

describe("adding a widget to a home tab", () => {
  it("loads the tab, its widgets and what widgets may be", async () => {
    apiClient.home.homeTabLoad.mockResolvedValue({
      tab: { ref_id: "t" },
      widgets: [{ ref_id: "w" }],
    } as never);
    apiClient.home.homeConfigLoad.mockResolvedValue({
      widget_constraints: { c: 1 },
    } as never);

    expect(
      await page.loader(loaderArgs(`${PATH}?row=1&col=2`, PARAMS)),
    ).toEqual({
      widgetConstraints: { c: 1 },
      tab: { ref_id: "t" },
      widgets: [{ ref_id: "w" }],
    });
    expect(apiClient.home.homeTabLoad).toHaveBeenCalledWith({
      ref_id: "t",
      allow_archived: false,
    });
  });

  it("adds it where it was placed and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        type: WidgetType.MOTD,
        dimension: WidgetDimension.DIM_1X1,
        widgetRow: "2",
        widgetCol: "0",
      },
      calls: "home.homeWidgetCreate",
      with: {
        home_tab_ref_id: "t",
        the_type: WidgetType.MOTD,
        row: 2,
        col: 0,
        dimension: WidgetDimension.DIM_1X1,
        properties: null,
      },
      returns: { new_widget: { ref_id: "w" } },
      to: "/app/workspace/home/settings/tabs/t/widgets/w",
    });
  });

  it("shows why the widget does not fit", async () => {
    apiClient.home.homeWidgetCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("row", "Overlaps another widget")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          {
            type: WidgetType.MOTD,
            dimension: WidgetDimension.DIM_1X1,
            widgetRow: "0",
            widgetCol: "0",
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("adding a widget to a home tab, shown", () => {
  const PATTERN = "/app/workspace/home/settings/tabs/:id/widgets/new";

  it("adds a widget of the type picked, where it was asked for", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: `${PATH}?row=1&col=0`,
      pattern: PATTERN,
      loaderData: {
        widgetConstraints: widgetConstraintsOf({
          [WidgetType.MOTD]: {
            big: [WidgetDimension.DIM_1X1],
            small: [WidgetDimension.DIM_1X1],
          },
          [WidgetType.CALENDAR_DAY]: {
            big: [WidgetDimension.DIM_2X1],
            small: [],
          },
        }),
        tab: aBigScreenTab("t", [
          [null, null],
          [null, null],
        ]),
        widgets: [],
      },
      action: posts.action,
    });

    await user.click(await screen.findByRole("combobox", { name: "Type" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: "Calendar For Today",
      }),
    );
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        type: WidgetType.CALENDAR_DAY,
        widgetRow: "1",
        widgetCol: "0",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find the tab!",
    error: "There was an error creating the widget! Please try again!",
  });
});
