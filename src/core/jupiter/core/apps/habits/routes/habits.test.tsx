import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { locationOf } from "#/core/testing/route-cases";
import * as page from "#/core/apps/habits/routes/habits";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the habits app", () => {
  it("opens on the habits, keeping the filters", async () => {
    expect(
      locationOf(
        await page.loader(loaderArgs("/app/workspace/apps/habits/?tags=t1")),
      ),
    ).toBe("/app/workspace/apps/habits/habits?tags=t1");
  });

  it("stays on a page inside it", async () => {
    expect(
      await page.loader(loaderArgs("/app/workspace/apps/habits/stacks")),
    ).toEqual({});
  });

  it("checks again only when going to the app itself", () => {
    const at = (path: string) =>
      page.shouldRevalidate({
        nextUrl: new URL(path, "http://localhost"),
      } as never);

    expect(at("/app/workspace/apps/habits")).toBe(true);
    expect(at("/app/workspace/apps/habits/stacks")).toBe(false);
  });
});

describe("the habits app, shown", () => {
  it("shows the page inside it", async () => {
    renderRoute(page, {
      path: "/app/workspace/apps/habits/stacks",
      pattern: "/app/workspace/apps/habits/stacks",
      loaderData: {},
      children: [{ index: true, Component: () => <p>The stacks</p> }],
    });

    expect(await screen.findByText("The stacks")).toBeTruthy();
  });
});
