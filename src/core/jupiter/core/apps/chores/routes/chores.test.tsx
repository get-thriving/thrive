import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { locationOf } from "#/core/testing/route-cases";
import * as page from "#/core/apps/chores/routes/chores";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the chores app", () => {
  it("opens on the chores, keeping the filters", async () => {
    expect(
      locationOf(
        await page.loader(loaderArgs("/app/workspace/apps/chores/?tags=t1")),
      ),
    ).toBe("/app/workspace/apps/chores/chores?tags=t1");
  });

  it("stays on a page inside it", async () => {
    expect(
      await page.loader(loaderArgs("/app/workspace/apps/chores/stacks")),
    ).toEqual({});
  });

  it("checks again only when going to the app itself", () => {
    const at = (path: string) =>
      page.shouldRevalidate({
        nextUrl: new URL(path, "http://localhost"),
      } as never);

    expect(at("/app/workspace/apps/chores")).toBe(true);
    expect(at("/app/workspace/apps/chores/stacks")).toBe(false);
  });
});

describe("the chores app, shown", () => {
  it("shows the page inside it", async () => {
    renderRoute(page, {
      path: "/app/workspace/apps/chores/stacks",
      pattern: "/app/workspace/apps/chores/stacks",
      loaderData: {},
      children: [{ index: true, Component: () => <p>The stacks</p> }],
    });

    expect(await screen.findByText("The stacks")).toBeTruthy();
  });
});
