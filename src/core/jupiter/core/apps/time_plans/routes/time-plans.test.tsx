import { screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import * as page from "#/core/apps/time_plans/routes/time-plans";
import { aTimePlan as somePlan } from "#/core/apps/time_plans/testing/time-plan";
import { renderRoute } from "#/core/testing/render";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

vi.mock("#/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/apps/time-plans";

function aTimePlan(refId: string, ownerRefId: string, rightNow: string) {
  return {
    time_plan: {
      ref_id: refId,
      period: RecurringTaskPeriod.WEEKLY,
      right_now: rightNow,
    },
    owner: { ref_id: ownerRefId },
  };
}

function withTimePlans(entries: unknown[]) {
  apiClient.timePlans.timePlanFind.mockResolvedValue({ entries } as never);
  apiClient.timePlans.timePlanLoadSettings.mockResolvedValue({
    periods: [],
  } as never);
  apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
}

describe("the time plans page", () => {
  it("loads the time plans, the settings and the tags", async () => {
    const entries = [aTimePlan("1", "ada", "2026-06-08")];
    withTimePlans(entries);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      entries,
      timePlanSettings: { periods: [] },
      allTags: [],
    });
  });

  it("opens the user's latest time plan", async () => {
    withTimePlans([
      aTimePlan("1", "ada", "2026-06-01"),
      aTimePlan("2", "ada", "2026-06-08"),
      aTimePlan("3", "bob", "2026-06-15"),
    ]);

    await page.loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBe(`${PATH}/2`);
  });

  it("opens nothing when there are no time plans", async () => {
    withTimePlans([]);

    await page.loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBeUndefined();
  });

  it("loads again after an action", () => {
    expect(
      page.shouldRevalidate({
        currentUrl: new URL(`http://localhost${PATH}/1`),
        nextUrl: new URL(`http://localhost${PATH}/1`),
        formMethod: "POST",
        defaultShouldRevalidate: true,
      } as never),
    ).toBe(true);
  });
});

const ADA = { ref_id: "1", name: "Ada Lovelace" };
const GRACE = { ref_id: "2", name: "Grace Hopper" };
const FOCUS = { ref_id: "t1", name: "focus" };
const REST = { ref_id: "t2", name: "rest" };

// Ada's plan of this week, tagged focus, and Grace's of June. Ada plans by
// the week, the month and the quarter, and has no plan of this quarter yet.
const ENTRIES = [
  {
    time_plan: somePlan("w25"),
    owner: ADA,
    tags: [FOCUS],
  },
  {
    time_plan: somePlan("jun", {
      period: RecurringTaskPeriod.MONTHLY,
      timeline: "2026/Q2/Jun",
      start_date: "2026-06-01" as never,
      end_date: "2026-06-30" as never,
    }),
    owner: GRACE,
    tags: null,
  },
];

function show(
  options: { query?: string; entries?: unknown[]; phone?: boolean } = {},
) {
  return renderRoute(page, {
    path: `${PATH}${options.query ?? ""}`,
    phone: options.phone ?? true,
    loaderData: {
      entries: options.entries ?? ENTRIES,
      timePlanSettings: {
        periods: [
          RecurringTaskPeriod.WEEKLY,
          RecurringTaskPeriod.MONTHLY,
          RecurringTaskPeriod.QUARTERLY,
        ],
      },
      allTags: [FOCUS, REST],
    },
    routes: [
      {
        path: `${PATH}/:id`,
        Component: () => <p>The plan page</p>,
      },
    ],
  });
}

describe("the page", () => {
  it("lists the plans by year and month, with whose they are", async () => {
    show();

    expect(await screen.findByRole("link", { name: /W25/u })).toBeTruthy();
    expect(screen.getByText("From @Grace Hopper")).toBeTruthy();
    expect(screen.getByText("June")).toBeTruthy();
  });

  it("offers to make the plans of now that are missing", async () => {
    show();

    await screen.findByRole("link", { name: /W25/u });
    const links = screen
      .getAllByRole("link")
      .map((link) => link.getAttribute("href"));
    expect(links).toContain(
      "/app/workspace/apps/time-plans/new?initialPeriod=quarterly&initialRightNow=2026-06-15",
    );
    expect(links).not.toContain(
      "/app/workspace/apps/time-plans/new?initialPeriod=weekly&initialRightNow=2026-06-15",
    );
  });

  it("keeps the plans with the tags asked for, and offers to make none", async () => {
    show({ query: "?time-plans%5Btags%5D=t1" });

    expect(await screen.findByRole("link", { name: /W25/u })).toBeTruthy();
    expect(screen.queryByText("From @Grace Hopper")).toBeNull();
    expect(
      screen
        .getAllByRole("link")
        .map((link) => link.getAttribute("href"))
        .filter((href) => href?.includes("initialPeriod")),
    ).toEqual([]);
  });

  it("filters by tag, when asked", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Tags" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: /focus/u,
      }),
    );

    await waitFor(() =>
      expect(screen.queryByText("From @Grace Hopper")).toBeNull(),
    );
  });

  it("says where to start without plans", async () => {
    show({ entries: [] });

    expect(await screen.findByText("You Have To Start Somewhere")).toBeTruthy();
  });

  it("opens the user's latest plan on a big screen", async () => {
    show({ phone: false });

    expect(await screen.findByText("The plan page")).toBeTruthy();
  });

  it("says so when the plans fail to load", async () => {
    renderRoute(page, {
      path: PATH,
      loader: () => {
        throw new Response("", { status: 500 });
      },
    });

    expect(
      await screen.findByText(
        "There was an error loading the time plans! Please try again!",
      ),
    ).toBeTruthy();
  });
});
