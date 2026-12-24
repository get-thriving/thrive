import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/workspace/access/api-keys/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/access/api-keys/new";

describe("the new API key page under access", () => {
  it("makes the key and gives it back, to be shown once", async () => {
    expect(
      await expectPost(page.action, {
        path: PATH,
        form: { name: "Laptop" },
        calls: "apiKey.aPiKeyCreate",
        with: { name: "Laptop" },
        returns: { api_key: { ref_id: "k", token: "secret" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { created: true, apiKey: { ref_id: "k", token: "secret" } },
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.apiKey.aPiKeyCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(actionArgs(PATH, { name: "Laptop" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new API key page", () => {
  function showNew(answer: unknown = null) {
    const posts = recordPosts(answer);
    const rendered = renderRoute(page, {
      path: PATH,
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("makes a key by the name given", async () => {
    const { posts, user } = showNew();

    await user.type(await screen.findByLabelText("Name"), "Laptop");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "create",
        name: "Laptop",
      });
  });

  it("shows the new key once, and copies it", async () => {
    const { user } = showNew({
      theType: "no-error-some-data",
      data: { created: true, apiKey: "secret" },
    });

    await user.type(await screen.findByLabelText("Name"), "Laptop");
    await user.click(screen.getByRole("button", { name: "Create" }));

    expect(await screen.findByText("secret")).toBeTruthy();
    const writeText = vi.spyOn(navigator.clipboard, "writeText");
    expect(screen.queryByLabelText("Name")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Copy" }));
    expect(writeText).toHaveBeenCalledWith("secret");
    expect(
      await screen.findByRole("button", { name: "Copied" }),
    ).toBeDisabled();
    for (const close of screen.getAllByRole("link", { name: "Close" })) {
      expect(close).toHaveAttribute("href", "/app/workspace/access");
    }
  });

  it("shows no key when the answer has none", async () => {
    const { user } = showNew({
      theType: "no-error-some-data",
      data: { created: true, apiKey: null },
    });

    await user.type(await screen.findByLabelText("Name"), "Laptop");
    await user.click(screen.getByRole("button", { name: "Create" }));

    expect(await screen.findByRole("button", { name: "Copy" })).toBeTruthy();
    expect(screen.queryByText(/Store it in a safe place/u)).toBeNull();
    await user.click(screen.getByRole("button", { name: "Copy" }));
    expect(screen.getByRole("button", { name: "Copy" })).toBeEnabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the API key! Please try again!",
  });
});
