import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { VisionStatus } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import * as page from "#/core/apps/life_plan/routes/life-plan/visions";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the visions page", () => {
  it("loads the visions", async () => {
    apiClient.lifePlan.visionFind.mockResolvedValue({
      entries: [{ vision: { ref_id: "3" } }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/life-plan/visions")),
    ).toEqual({ entries: [{ vision: { ref_id: "3" } }] });
  });

  it("always loads them again", () => {
    expect(page.shouldRevalidate({} as never)).toBe(true);
  });
});

describe("the visions page, shown", () => {
  const PATH = "/app/workspace/apps/life-plan/visions";

  it("lists the visions, with where each stands", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: {
        entries: [
          {
            vision: {
              ref_id: "v1",
              name: "Calm and strong",
              status: VisionStatus.ACTIVE,
            },
          },
          {
            vision: {
              ref_id: "v2",
              name: "Older dream",
              status: VisionStatus.OLD,
            },
          },
        ],
      },
    });

    expect(await screen.findByText("Calm and strong")).toBeTruthy();
    expect(screen.getByText("Older dream")).toBeTruthy();
    expect(
      screen
        .getByRole("link", { name: /Calm and strong/u })
        .getAttribute("href"),
    ).toBe("/app/workspace/apps/life-plan/visions/v1");
  });

  it("says to make one when there are none", async () => {
    renderRoute(page, { path: PATH, loaderData: { entries: [] } });

    expect(
      await screen.findByText(
        "There are no visions to show. You can create a new vision draft.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the visions! Please try again!",
  });
});
