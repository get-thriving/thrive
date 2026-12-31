import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/docs/routes/docs/$dirId/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/docs/7/new";
const PARAMS = { dirId: "7" };

describe("the new folder page", () => {
  it("checks the folder it goes in is there", async () => {
    apiClient.docs.dirLoad.mockResolvedValue({ dir: { ref_id: "7" } } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({ dirId: "7" });
  });

  it("is not found for a folder that is not there", async () => {
    apiClient.docs.dirLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("makes the folder inside the folder and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { name: "Recipes" },
      calls: "docs.dirCreate",
      with: { name: "Recipes", parent_dir_ref_id: "7" },
      returns: { new_dir: { ref_id: "8" } },
      to: "/app/workspace/apps/docs/8",
    });
  });

  it("comes back to make another", async () => {
    apiClient.docs.dirCreate.mockResolvedValue({
      new_dir: { ref_id: "8" },
    } as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: CREATE_AND_ANOTHER_INTENT, name: "Recipes" },
        PARAMS,
      ),
    );

    expect(locationOf(result)).toMatch(/docs\/7\/new\?/u);
  });
});

describe("the new folder page, shown", () => {
  const PATTERN = "/app/workspace/apps/docs/:dirId/new";

  it("posts the folder to make", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { dirId: "7" },
      action: posts.action,
    });

    await user.type(
      await screen.findByRole("textbox", { name: "Name" }),
      "Office",
    );
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Office" });
  });

  it("starts at the name, and makes the folder and the next one on Enter", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { dirId: "7" },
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

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find the parent folder!",
    error: "There was an error creating the folder! Please try again!",
  });
});
