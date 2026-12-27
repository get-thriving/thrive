import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Circle } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost } from "#/core/testing/route-cases";
import { aCircle } from "#/core/apps/prm/testing/prm";
import * as page from "#/core/apps/prm/routes/prm/circles/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/circles/c1";
const PARAMS = { id: "c1" };

describe("the circle page", () => {
  it("loads the circle", async () => {
    apiClient.prm.circleLoad.mockResolvedValue({
      circle: { ref_id: "c1" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      circle: { ref_id: "c1" },
    });
  });

  it("is not found for a circle that is not there", async () => {
    apiClient.prm.circleLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the circle", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "row", row: "name", name: "Friends" },
      calls: "prm.circleUpdate",
      with: { ref_id: "c1", name: { should_change: true, value: "Friends" } },
      to: null,
    });
  });

  it.each([
    ["archive", "circleArchive"],
    ["remove", "circleRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `prm.${method}`,
      with: { ref_id: "c1" },
      to: "/app/workspace/apps/prm/circles",
    });
  });
});

describe("the circle page, shown", () => {
  const PATTERN = "/app/workspace/apps/prm/circles/:id";

  function show(circle: Circle) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { circle },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("renames the circle", async () => {
    const { user, posts } = show(aCircle("c1", "Friends"));

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Friends");
    await user.clear(name);
    await user.type(name, "Old friends{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Old friends" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("changes nothing of an archived circle", async () => {
    show({ ...aCircle("c1", "Friends"), archived: true });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find circle with ID c1!",
    error: "There was an error loading circle with ID c1! Please try again!",
  });
});

describe("the circle page's revalidation", () => {
  const after = (form: Record<string, string>) => {
    const formData = new FormData();
    for (const [key, value] of Object.entries(form)) {
      formData.set(key, value);
    }
    const url = new URL(PATH, "http://localhost");
    return page.shouldRevalidate!({
      currentUrl: url,
      nextUrl: url,
      currentParams: {},
      nextParams: {},
      formMethod: "POST",
      formAction: PATH,
      formData,
      defaultShouldRevalidate: true,
    } as never);
  };

  it("does not load it again after its row, as the row shows it", () => {
    expect(after({ intent: "row", row: "name" })).toBe(false);
  });

  it("does after anything else", () => {
    expect(after({ intent: "archive" })).toBe(true);
  });
});
