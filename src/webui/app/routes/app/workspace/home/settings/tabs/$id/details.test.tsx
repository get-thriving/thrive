import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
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

  it("renames it and goes back to it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Evening", icon: "🌙" },
      calls: "home.homeTabUpdate",
      with: {
        ref_id: "t",
        name: { should_change: true, value: "Evening" },
        icon: { should_change: true, value: "🌙" },
      },
      to: "/app/workspace/home/settings/tabs/t",
    });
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

  it("renames the tab, keeping its icon", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { tab: { ...aBigScreenTab("t", []), icon: "☀️" } },
      action: posts.action,
    });

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Tab t");
    await user.clear(name);
    await user.type(name, "Mornings");
    await user.click(screen.getByRole("button", { name: "Update" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update",
        name: "Mornings",
        icon: "☀️",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find tab #t!",
    error: "There was an error loading tab #t! Please try again!",
  });
});
