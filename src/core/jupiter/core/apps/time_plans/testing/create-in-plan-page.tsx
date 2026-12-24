// The cases every page that makes something from a time plan shares (ADR
// 0027): it shows its form in the plan's store and goes back to the plan, and
// its error boundary says what it was making.
//
//   describeCreateInPlanPage({ page, path: "new-habit", label: "New habit",
//     loaderData, error: "There was an error creating the habit! ..." });
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { inAPlan } from "#/core/apps/time_plans/testing/in-a-plan";
import { type RouteModule, renderRoute } from "#/core/testing/render";

const PLAN = "/app/workspace/apps/time-plans/tp";
const VIEW = "time-plan%5Bview%5D=list";

export interface CreateInPlanPage {
  page: RouteModule;
  // The page's own part of the address, as `new-habit`.
  path: string;
  // What its header says: its route's label.
  label: string;
  loaderData: unknown;
  // What its error boundary says.
  error: string;
}

export function describeCreateInPlanPage(about: CreateInPlanPage) {
  function show(query = VIEW) {
    return renderRoute(about.page, {
      path: `${PLAN}/${about.path}?${query}`,
      pattern: `/app/workspace/apps/time-plans/:id/${about.path}`,
      loaderData: about.loaderData,
      wrapper: inAPlan(),
    });
  }

  describe("the page", () => {
    it("shows its form, and goes back to the plan in its view", async () => {
      show();

      expect(
        await screen.findByRole("button", { name: about.label }),
      ).toBeTruthy();
      expect(screen.getByRole("textbox", { name: "Name" })).toBeTruthy();
      expect(
        screen.getByRole("link", { name: "Close" }).getAttribute("href"),
      ).toBe(`${PLAN}?${VIEW}`);
    });

    it("says so when it fails", async () => {
      renderRoute(about.page, {
        path: `${PLAN}/${about.path}?${VIEW}`,
        pattern: `/app/workspace/apps/time-plans/:id/${about.path}`,
        loader: () => {
          throw new Response("", { status: 500 });
        },
      });

      expect(await screen.findByText(about.error)).toBeTruthy();
      expect(
        screen.getByRole("link", { name: "Close" }).getAttribute("href"),
      ).toBe(`${PLAN}?${VIEW}`);
    });
  });

  return { show };
}
