import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { aCircle } from "#/core/apps/prm/testing/prm";
import * as page from "#/core/apps/prm/routes/prm/circles";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the circles page", () => {
  it("loads the circles", async () => {
    apiClient.prm.circleFind.mockResolvedValue({
      circles: [{ ref_id: "c1" }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/prm/circles")),
    ).toEqual({ circles: [{ ref_id: "c1" }] });
  });
});

describe("the circles page, shown", () => {
  const PATH = "/app/workspace/apps/prm/circles";

  it("lists the circles", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: { circles: [aCircle("f", "Friends")] },
    });

    expect(
      (await screen.findByRole("link", { name: /Friends/u })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/apps/prm/circles/f");
  });

  it("says to make one when there are none", async () => {
    renderRoute(page, { path: PATH, loaderData: { circles: [] } });

    expect(
      await screen.findByText(
        "There are no circles to show. You can create a new circle.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the circles! Please try again!",
  });
});
