import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { aChoreStack } from "#/core/apps/chores/testing/chore";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/chores/routes/chores/stacks";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the chore stacks page", () => {
  it("loads the stacks", async () => {
    apiClient.chores.choreStackFind.mockResolvedValue({
      entries: [{ chore_stack: { ref_id: "s1" } }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/chores/stacks")),
    ).toEqual({ entries: [{ chore_stack: { ref_id: "s1" } }] });
  });
});

describe("the chore stacks page, shown", () => {
  const PATH = "/app/workspace/apps/chores/stacks";

  it("lists the stacks, with whose they are and what they are tied to", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: {
        entries: [
          {
            chore_stack: aChoreStack("s2", "Evening"),
            owner: { ref_id: "2", name: "Grace" },
            tags: [aTag("t", "Focus")],
            contacts: [{ ref_id: "c", name: "Alan" }],
            location: { ref_id: "l", name: "Home" },
          },
          {
            chore_stack: aChoreStack("s1", "Morning"),
            owner: { ref_id: "1", name: "Ada" },
          },
        ],
      },
    });

    expect(await screen.findByText("Morning")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Evening/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/chores/stacks/s2");
    expect(screen.getByText("From @Grace")).toBeTruthy();
    expect(screen.queryByText("From @Ada")).toBeNull();
    expect(screen.getByText(/Focus/u)).toBeTruthy();
    expect(screen.getByText(/Alan/u)).toBeTruthy();
    expect(screen.getByText(/Home/u)).toBeTruthy();
  });

  it("says to make one when there are none", async () => {
    renderRoute(page, { path: PATH, loaderData: { entries: [] } });

    expect(
      await screen.findByText(
        "There are no chore stacks to show. You can create a new stack.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading chore stacks! Please try again!",
  });
});
