import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { aBigScreenTab } from "@jupiter/core/home/testing/home-tab";

import * as page from "~/routes/app/workspace/home/settings/tabs/$id/details";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/home/settings/tabs/t/details";
const PARAMS = { id: "t" };

describe("a home tab's details", () => {
  it("loads the tab, archived or not", async () => {
    apiClient.home.homeTabLoad.mockResolvedValue({
      tab: { ref_id: "t" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      tab: { ref_id: "t" },
    });
    expect(apiClient.home.homeTabLoad).toHaveBeenCalledWith({
      ref_id: "t",
      allow_archived: true,
    });
  });

  it.each([
    [
      { row: "name", name: "Evening" },
      {
        name: { should_change: true, value: "Evening" },
        icon: { should_change: false },
      },
    ],
    [
      { row: "icon", icon: "🌙" },
      {
        name: { should_change: false },
        icon: { should_change: true, value: "🌙" },
      },
    ],
    [
      { row: "icon", icon: "" },
      {
        name: { should_change: false },
        icon: { should_change: true, value: null },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.home.homeTabUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.home.homeTabUpdate).toHaveBeenCalledWith({
      ref_id: "t",
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.home.homeTabUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it.each([
    ["archive", "home.homeTabArchive", "/app/workspace/home/settings/tabs/t"],
    ["remove", "home.homeTabRemove", "/app/workspace/home/settings"],
  ])("does %s", async (intent, calls, to) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls,
      with: { ref_id: "t" },
      to,
    });
  });
});

describe("a home tab's details, shown", () => {
  const PATTERN = "/app/workspace/home/settings/tabs/:id/details";

  function show() {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { tab: { ...aBigScreenTab("t", []), icon: "☀️" } },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("saves the name as a row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Tab t");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Update" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Mornings{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Mornings" });
  });

  it("posts no empty name", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "{Enter}");

    expect(await screen.findByText(/A tab needs a name/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("saves the icon cleared as its row", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Clear" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "icon", icon: "" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find tab #t!",
    error: "There was an error loading tab #t! Please try again!",
  });
});
