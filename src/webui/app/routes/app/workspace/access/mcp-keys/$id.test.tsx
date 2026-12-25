import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/workspace/access/mcp-keys/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/access/mcp-keys/k";
const PARAMS = { id: "k" };

describe("the MCP key page under access", () => {
  it("loads the key, archived or not", async () => {
    apiClient.mcpKey.mCpKeyLoad.mockResolvedValue({
      mcp_key: { ref_id: "k" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      mcpKey: { ref_id: "k" },
    });
    expect(apiClient.mcpKey.mCpKeyLoad).toHaveBeenCalledWith({
      ref_id: "k",
      allow_archived: true,
    });
  });

  it("is not found for a key that is not there", async () => {
    apiClient.mcpKey.mCpKeyLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the key and stays on it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Laptop" },
      calls: "mcpKey.mCpKeyUpdate",
      with: { ref_id: "k", name: { should_change: true, value: "Laptop" } },
      to: PATH,
    });
  });

  it("archives the key and goes back to the access page", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "mcpKey.mCpKeyArchive",
      with: { ref_id: "k" },
      to: "/app/workspace/access",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.mcpKey.mCpKeyUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "update", name: "Laptop" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the MCP key page", () => {
  function showKey(archived = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/access/mcp-keys/:id",
      loaderData: {
        mcpKey: { ref_id: "k", name: "Laptop", archived },
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("shows the key's name, and saves a new one", async () => {
    const { posts, user } = showKey();

    expect(await screen.findByDisplayValue("Laptop")).toBeTruthy();
    const name = screen.getByLabelText("Name");
    await user.clear(name);
    await user.type(name, "Desktop");
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "update",
        name: "Desktop",
      });
  });

  it("archives the key, once asked to confirm", async () => {
    const { posts, user } = showKey();

    await user.click(await screen.findByRole("button", { name: "Menu" }));
    await user.click(screen.getByRole("menuitem", { name: /Archive…/u }));
    await user.click(await screen.findByRole("button", { name: /Yes/u }));

    await expect.poll(() => posts.last()).toMatchObject({ intent: "archive" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/access/mcp-keys/:id",
    notFound: "Could not find MCP key k!",
    error: "There was an error loading the MCP key! Please try again!",
  });
});
