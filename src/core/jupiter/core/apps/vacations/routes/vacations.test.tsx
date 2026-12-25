import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import * as page from "#/core/apps/vacations/routes/vacations";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { locationOf } from "#/core/testing/route-cases";

describe("the vacations app", () => {
  it.each(["/app/workspace/apps/vacations", "/app/workspace/apps/vacations/"])(
    "opens on the vacations from %s",
    async (path) => {
      expect(locationOf(await page.loader(loaderArgs(path)))).toBe(
        "/app/workspace/apps/vacations/vacation",
      );
    },
  );

  it("stays on a page inside it", async () => {
    expect(
      await page.loader(loaderArgs("/app/workspace/apps/vacations/wish-list")),
    ).toEqual({});
  });

  it("checks again only when going to the app itself", () => {
    const at = (path: string) =>
      page.shouldRevalidate({
        nextUrl: new URL(path, "http://localhost"),
      } as never);

    expect(at("/app/workspace/apps/vacations")).toBe(true);
    expect(at("/app/workspace/apps/vacations/wish-list")).toBe(false);
  });
});

describe("the vacations app, shown", () => {
  it("shows the page inside it", async () => {
    renderRoute(page, {
      path: "/app/workspace/apps/vacations/wish-list",
      pattern: "/app/workspace/apps/vacations/wish-list",
      loaderData: {},
      children: [{ index: true, Component: () => <p>The wish list</p> }],
    });

    expect(await screen.findByText("The wish list")).toBeTruthy();
  });
});
