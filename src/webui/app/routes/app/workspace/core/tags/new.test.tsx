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
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";

import * as page from "~/routes/app/workspace/core/tags/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/tags/new";

describe("the new tag page", () => {
  it("makes the tag and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { name: "home" },
      calls: "tags.tagCreate",
      with: { name: "home" },
      returns: { new_tag: { ref_id: "1" } },
      to: "/app/workspace/core/tags/1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.tags.tagCreate.mockResolvedValue({
      new_tag: { ref_id: "1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, name: "home" }),
    );

    expect(locationOf(result)).toMatch(/tags\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.tags.tagCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, { name: "home" }))).toMatchObject(
      {
        theType: "some-error-no-data",
      },
    );
  });
});

describe("the new tag page, shown", () => {
  it.each([
    ["Create", "create"],
    ["Create & Another", "create-and-another"],
  ])("posts the name given, with %s", async (button, intent) => {
    const posts = recordPosts();
    const { user } = renderRoute(page, { path: PATH, action: posts.action });

    await user.type(await screen.findByLabelText("Name"), "home");
    await user.click(screen.getByRole("button", { name: button }));

    await expect.poll(() => posts.last()).toEqual({ intent, name: "home" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the tag! Please try again!",
  });
});
