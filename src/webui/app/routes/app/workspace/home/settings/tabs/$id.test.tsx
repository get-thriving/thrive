import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import {
  aBigScreenTab,
  aSmallScreenTab,
  aWidget,
} from "@jupiter/core/home/testing/home-tab";
import { WidgetDimension, WidgetType } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/home/settings/tabs/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/home/settings/tabs/t";
const PARAMS = { id: "t" };

describe("a home tab", () => {
  it("loads it, the archived ones too", async () => {
    apiClient.home.homeTabLoad.mockResolvedValue({
      tab: { ref_id: "t" },
      widgets: [],
    } as never);

    expect(await page.loader(loaderArgs(`${PATH}?action=add`, PARAMS))).toEqual(
      {
        tab: { ref_id: "t" },
        widgets: [],
      },
    );
    expect(apiClient.home.homeTabLoad).toHaveBeenCalledWith({
      ref_id: "t",
      allow_archived: true,
    });
  });

  it("is ready to add a widget when it is opened without saying what for", async () => {
    expect(
      locationOf(await page.loader(loaderArgs(`${PATH}?row=1`, PARAMS))),
    ).toBe(`${PATH}?row=1&action=add`);
  });

  it("is ready to move the widget it is opened on", async () => {
    expect(
      locationOf(
        await page.loader(
          loaderArgs(`${PATH}/widgets/w`, { ...PARAMS, widgetId: "w" }),
        ),
      ),
    ).toBe(`${PATH}/widgets/w?action=move`);
  });

  it.each([
    ["archive", "home.homeTabArchive"],
    ["remove", "home.homeTabRemove"],
  ])("does %s and goes back to the settings", async (intent, calls) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls,
      with: { ref_id: "t" },
      to: "/app/workspace/home/settings",
    });
  });
});

describe("a home tab, shown", () => {
  const PATTERN = "/app/workspace/home/settings/tabs/:id";
  const MOTD = aWidget("w1", WidgetType.MOTD, WidgetDimension.DIM_1X1, 0, 0);
  const WIDE = aWidget(
    "w2",
    WidgetType.KEY_HABITS_STREAKS,
    WidgetDimension.DIM_2X1,
    1,
    0,
  );
  const TALL = aWidget(
    "w3",
    WidgetType.HABIT_INBOX_TASKS,
    WidgetDimension.DIM_KX1,
    0,
    2,
  );
  // Three columns, three rows: the message in the top left, a wide widget
  // across the second row, and a widget as tall as there is in the third
  // column, top to bottom.
  const BIG = {
    ...aBigScreenTab("t", [
      ["w1", "w2", null],
      [null, "w2", null],
      ["w3", null, null],
    ]),
  };
  const SMALL = aSmallScreenTab("t", ["w1", null, "w3", null]);

  function show(tab: unknown, action: string, query = "") {
    return renderRoute(page, {
      path: `${PATH}?action=${action}${query}`,
      pattern: PATTERN,
      loaderData: {
        tab,
        widgets: [MOTD, WIDE, TALL].map((widget) => ({
          ...widget,
          home_tab_ref_id: "t",
        })),
      },
    });
  }

  function hrefs(name: string): Array<string | null> {
    return screen
      .queryAllByRole("link", { name })
      .map((link) => link.getAttribute("href"));
  }

  it("offers to add a widget in each free cell of a big screen tab", async () => {
    show(BIG, "add");

    expect(
      await screen.findByRole("link", { name: "Message of the Day" }),
    ).toHaveAttribute("href", `${PATH}/widgets/w1?action=move`);
    expect(
      screen.getByRole("link", { name: "Key Habits Streaks" }),
    ).toBeTruthy();
    expect(screen.getByRole("link", { name: "Habit Tasks" })).toBeTruthy();
    // The cells under the tall widget are its, and none to add to.
    expect(hrefs("Add").sort()).toEqual([
      `${PATH}/widgets/new?action=add&row=0&col=1`,
      `${PATH}/widgets/new?action=add&row=2&col=0`,
      `${PATH}/widgets/new?action=add&row=2&col=1`,
    ]);
    expect(hrefs("Move")).toEqual([]);
  });

  it("offers where to move a widget to on a big screen tab", async () => {
    show(BIG, "move", "&row=2&col=1");

    expect(await screen.findAllByRole("link", { name: "Move" })).toHaveLength(
      3,
    );
    expect(hrefs("Move")).toContain(`${PATH}?action=move&row=0&col=1`);
    expect(hrefs("Add")).toEqual([]);
  });

  it.each([
    ["add", "Add", `${PATH}/widgets/new?action=add&row=1&col=0`],
    ["move", "Move", `${PATH}?action=move&row=1&col=0`],
  ])(
    "lays a phone tab out a row at a time, to %s to",
    async (action, name, href) => {
      show(SMALL, action, "&row=1&col=0");

      expect(
        await screen.findByRole("link", { name: "Message of the Day" }),
      ).toBeTruthy();
      expect(screen.getByRole("link", { name: "Habit Tasks" })).toBeTruthy();
      // The last row is under the tall widget.
      expect(hrefs(name)).toEqual([href]);
    },
  );

  it("links to the new widget and the tab's details", async () => {
    show(BIG, "add");

    expect(await screen.findByRole("link", { name: "New" })).toHaveAttribute(
      "href",
      `${PATH}/widgets/new`,
    );
    expect(screen.getByRole("link", { name: "Details" })).toHaveAttribute(
      "href",
      `${PATH}/details`,
    );
  });

  itExplainsLoadErrors(page, {
    path: `${PATH}?action=add`,
    pattern: PATTERN,
    notFound: "Could not find tab #t!",
    error: "There was an error loading tab #t! Please try again!",
  });
});
