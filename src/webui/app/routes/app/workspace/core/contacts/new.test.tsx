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

import * as page from "~/routes/app/workspace/core/contacts/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/contacts/new";

describe("the new contact page", () => {
  it("makes the contact and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { name: "Ada" },
      calls: "contacts.contactCreate",
      with: { name: "Ada" },
      returns: { new_contact: { ref_id: "1" } },
      to: "/app/workspace/core/contacts/1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.contacts.contactCreate.mockResolvedValue({
      new_contact: { ref_id: "1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, name: "Ada" }),
    );

    expect(locationOf(result)).toMatch(/contacts\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.contacts.contactCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, { name: "Ada" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new contact page, shown", () => {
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
    error: "There was an error creating the contact! Please try again!",
  });
});
