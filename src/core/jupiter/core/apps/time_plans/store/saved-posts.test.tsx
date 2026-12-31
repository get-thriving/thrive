import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {
  createRoutesStub,
  Link,
  Outlet,
  useFetcher,
  useLoaderData,
} from "react-router";
import { describe, expect, it } from "vitest";

import {
  ignoringTimePlanQueryChanges,
  TIME_PLAN_OWNED_PARAMS,
} from "#/core/apps/time_plans/should-revalidate";
import {
  TimePlanStoreProvider,
  useTimePlanStore,
} from "#/core/apps/time_plans/store/context";
import {
  deltaFromPost,
  tellingSavedPosts,
  useSavedPosts,
} from "#/core/apps/time_plans/store/saved-posts";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import {
  aGlobalError,
  noErrorNoData,
  noErrorSomeData,
} from "#/core/infra/action-result";
import { basicShouldRevalidate } from "#/core/infra/should-revalidate";

const READ = anActivity("1", "TodoTask:std:3", {
  name: "Read" as never,
  version: 1,
});
const READ_MORE = { ...READ, name: "Read more" as never, version: 2 };
const SOURCES = { plan: { activities: [READ] } };

describe("deltaFromPost", () => {
  it("takes the entities the action updated, and nothing else it says", () => {
    expect(
      deltaFromPost(
        noErrorSomeData({
          updated_time_plan_activity: READ,
          updated_inbox_task: null,
          something_else: READ,
        }),
      ),
    ).toEqual({ activities: [READ] });
  });

  it("is empty for a post with no entities", () => {
    expect(deltaFromPost(undefined)).toEqual({});
    expect(deltaFromPost(noErrorNoData())).toEqual({});
    expect(deltaFromPost(aGlobalError("No"))).toEqual({});
  });
});

describe("useSavedPosts", () => {
  function Plan() {
    const loads = useLoaderData<{ loads: number }>();
    useSavedPosts(loads);
    const { entities } = useTimePlanStore();
    return (
      <>
        <p>
          {entities.activities["1"].name}, loaded {loads.loads}
        </p>
        <Outlet />
      </>
    );
  }

  function Panel() {
    const fetcher = useFetcher();
    return (
      <>
        <button
          onClick={() =>
            void fetcher.submit(
              { intent: "row" },
              { method: "post", action: "/save" },
            )
          }
        >
          Save
        </button>
        <Link to="/plans/1">Close</Link>
      </>
    );
  }

  // The plan with a panel open. Its loader answers at once the first time, and
  // after that once `finish` is called for that load.
  function open(result: unknown) {
    let loads = 0;
    const waiting = new Map<number, () => void>();
    const Page = createRoutesStub([
      {
        // Something around the plan loads with every navigation, which is when
        // React Router drops the reload of a post before it.
        path: "/plans",
        loader: () => null,
        shouldRevalidate: () => true,
        children: [
          {
            path: ":id",
            Component: () => (
              <TimePlanStoreProvider sources={SOURCES}>
                <Plan />
              </TimePlanStoreProvider>
            ),
            loader: async () => {
              const load = ++loads;
              if (load > 1) {
                await new Promise<void>((resolve) =>
                  waiting.set(load, resolve),
                );
              }
              return { loads: load };
            },
            // As the plan's own: going from one of its panels to another is no
            // reason to load it.
            shouldRevalidate: tellingSavedPosts(
              ignoringTimePlanQueryChanges(
                basicShouldRevalidate,
                TIME_PLAN_OWNED_PARAMS,
              ),
            ),
            children: [{ path: "panel", Component: Panel }],
          },
        ],
      },
      { path: "/save", action: () => result },
    ]);
    render(<Page initialEntries={["/plans/1/panel"]} />);
    return {
      user: userEvent.setup(),
      loads: () => loads,
      finish: (load: number) => act(async () => waiting.get(load)!()),
    };
  }

  it("shows what was saved before the plan is loaded again", async () => {
    const page = open(
      noErrorSomeData({ updated_time_plan_activity: READ_MORE }),
    );
    await screen.findByText("Read, loaded 1");

    await page.user.click(screen.getByText("Save"));
    expect(await screen.findByText("Read more, loaded 1")).toBeTruthy();

    await waitFor(() => expect(page.loads()).toBe(2));
    await page.finish(2);
    expect(await screen.findByText("Read more, loaded 2")).toBeTruthy();
    expect(page.loads()).toBe(2);
  });

  it("loads the plan again when closing the panel dropped the reload", async () => {
    const page = open(noErrorNoData());
    await screen.findByText("Read, loaded 1");

    await page.user.click(screen.getByText("Save"));
    await waitFor(() => expect(page.loads()).toBe(2));
    await page.user.click(screen.getByText("Close"));

    await waitFor(() => expect(page.loads()).toBe(3));
    await page.finish(3);
    expect(await screen.findByText("Read, loaded 3")).toBeTruthy();
    expect(page.loads()).toBe(3);
  });

  it("does not load the plan again for a post that was refused", async () => {
    const page = open(aGlobalError("No"));
    await screen.findByText("Read, loaded 1");

    await page.user.click(screen.getByText("Save"));
    await waitFor(() => expect(page.loads()).toBe(2));
    await page.user.click(screen.getByText("Close"));

    await waitFor(() => expect(screen.queryByText("Close")).toBeNull());
    expect(page.loads()).toBe(2);
  });
});
