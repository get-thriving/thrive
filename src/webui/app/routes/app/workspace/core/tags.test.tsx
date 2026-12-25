import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/core/tags";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the tags list", () => {
  it("loads the tags that are not archived", async () => {
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "1" }],
    } as never);

    expect(await page.loader(loaderArgs("/app/workspace/core/tags"))).toEqual({
      tags: [{ ref_id: "1" }],
    });
    expect(apiClient.tags.tagFind).toHaveBeenCalledWith({
      allow_archived: false,
    });
  });
});

describe("the tags list, shown", () => {
  it("lists the tags by name", async () => {
    renderRoute(page, {
      path: "/app/workspace/core/tags",
      loaderData: {
        tags: [
          { ref_id: "2", name: "work" },
          { ref_id: "1", name: "home" },
        ],
      },
    });

    const links = await screen.findAllByRole("link", {
      name: /^#(home|work)$/u,
    });
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/app/workspace/core/tags/1",
      "/app/workspace/core/tags/2",
    ]);
  });

  it("says when there are none", async () => {
    renderRoute(page, {
      path: "/app/workspace/core/tags",
      loaderData: { tags: [] },
    });

    expect(await screen.findByText("No Tags")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: "/app/workspace/core/tags",
    error: "There was an error loading the tags! Please try again!",
  });
});
