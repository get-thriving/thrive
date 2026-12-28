import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { aSmartList } from "#/core/apps/smart_lists/testing/smart-list";
import * as page from "#/core/apps/smart_lists/routes/smart-lists/$id/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/smart-lists/1/new";
const PARAMS = { id: "1" };

describe("the new item page", () => {
  it("loads the list the item goes in", async () => {
    apiClient.smartLists.smartListLoad.mockResolvedValue({
      smart_list: { ref_id: "1" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      smartList: { ref_id: "1" },
    });
  });

  it("adds the item to the list and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { name: "Dune", isDone: "on", url: "https://dune.example" },
      calls: "smartLists.smartListItemCreate",
      with: {
        smart_list_ref_id: "1",
        name: "Dune",
        is_done: true,
        url: "https://dune.example",
      },
      returns: { new_smart_list_item: { ref_id: "5" } },
      to: "/app/workspace/apps/smart-lists/1/5",
    });
  });

  it("sends no link for an empty one", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { name: "Dune", url: "" },
      calls: "smartLists.smartListItemCreate",
      with: {
        smart_list_ref_id: "1",
        name: "Dune",
        is_done: false,
        url: undefined,
      },
      returns: { new_smart_list_item: { ref_id: "5" } },
      to: "/app/workspace/apps/smart-lists/1/5",
    });
  });

  it("comes back to make another", async () => {
    apiClient.smartLists.smartListItemCreate.mockResolvedValue({
      new_smart_list_item: { ref_id: "5" },
    } as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: CREATE_AND_ANOTHER_INTENT, name: "Dune" },
        PARAMS,
      ),
    );

    expect(locationOf(result)).toMatch(/smart-lists\/1\/new\?/u);
  });
});

describe("the new smart list item page, shown", () => {
  const PATTERN = "/app/workspace/apps/smart-lists/:id/new";

  it("posts the item to add", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { smartList: aSmartList("1") },
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Read Emma");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Read Emma" });
  });

  it("starts at the name, and makes the item and the next one on Enter", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { smartList: aSmartList("1") },
      action: posts.action,
    });

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveFocus();
    expect(
      screen.getByText("↵ creates and starts the next · ⌘↵ creates and opens"),
    ).toBeTruthy();
    await user.type(name, "Fresh{Enter}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-and-another", name: "Fresh" });
  });

  it("keeps the optional fields under More fields", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { smartList: aSmartList("1") },
    });

    const more = await screen.findByRole("button", { name: "More fields" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    await user.click(more);

    expect(
      screen.getByRole("button", { name: "Fewer fields" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find the smart list item!",
    error: "There was an error creating the smart list item! Please try again!",
  });
});
