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

import * as page from "~/routes/app/workspace/core/contacts/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/contacts/1";
const PARAMS = { id: "1" };

describe("the contact page", () => {
  it("loads the contact, archived or not", async () => {
    apiClient.contacts.contactLoad.mockResolvedValue({
      contact: { ref_id: "1" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      contact: { ref_id: "1" },
    });
    expect(apiClient.contacts.contactLoad).toHaveBeenCalledWith({
      ref_id: "1",
      allow_archived: true,
    });
  });

  it("is not found for a contact that is not there", async () => {
    apiClient.contacts.contactLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the contact and stays on it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Ada" },
      calls: "contacts.contactUpdate",
      with: { ref_id: "1", name: { should_change: true, value: "Ada" } },
      to: PATH,
    });
  });

  it("archives the contact and goes back to the list", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "contacts.contactArchive",
      with: { ref_id: "1" },
      to: "/app/workspace/core/contacts",
    });
  });

  it("removes the contact and goes back to the list", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "contacts.contactRemove",
      with: { ref_id: "1" },
      to: "/app/workspace/core/contacts",
    });
  });

  it("refuses an intent it does not know", async () => {
    await expect(
      page.action(actionArgs(PATH, { intent: "fly" }, PARAMS)),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.contacts.contactUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Taken")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "update", name: "Ada" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the contact page, shown", () => {
  function showContact(archived = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/core/contacts/:id",
      loaderData: { contact: { ref_id: "1", name: "home", archived } },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("renames the contact", async () => {
    const { posts, user } = showContact();

    const name = await screen.findByDisplayValue("home");
    await user.clear(name);
    await user.type(name, "house");
    await user.click(screen.getByRole("button", { name: "Update" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "update", name: "house" });
  });

  it.each([
    [/Archive…/u, "archive", false],
    [/Delete permanently…/u, "remove", true],
  ])("does %s, once asked to confirm", async (entry, intent, archived) => {
    const { posts, user } = showContact(archived);

    await user.click(await screen.findByRole("button", { name: "Menu" }));
    await user.click(screen.getByRole("menuitem", { name: entry }));
    await user.click(await screen.findByRole("button", { name: /Yes/u }));

    await expect.poll(() => posts.last()).toMatchObject({ intent });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/contacts/:id",
    notFound: "Could not find contact #1!",
    error: "There was an error loading contact #1! Please try again!",
  });
});
