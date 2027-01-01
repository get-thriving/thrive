import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/smart_lists/routes/smart-lists/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/smart-lists/new";

describe("the new smart list page", () => {
  it("makes the list and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { name: "Books", icon: "📚" },
      calls: "smartLists.smartListCreate",
      with: { name: "Books", icon: "📚" },
      returns: { new_smart_list: { ref_id: "1" } },
      to: "/app/workspace/apps/smart-lists/1",
    });
  });

  it("goes back to the initiative it was made for, to set its target", async () => {
    await expectPost(page.action, {
      path: `${PATH}?forInitiative=3&initiativeRole=outcome`,
      form: { name: "Books", icon: "📚" },
      calls: "smartLists.smartListCreate",
      with: expect.objectContaining({ name: "Books" }),
      returns: { new_smart_list: { ref_id: "7" } },
      to: "/app/workspace/apps/initiatives/3/measures/new?role=outcome&subject=SmartList%3Astd%3A7",
    });
  });

  it("comes back to make another", async () => {
    apiClient.smartLists.smartListCreate.mockResolvedValue({
      new_smart_list: { ref_id: "1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, name: "Books" }),
    );

    expect(locationOf(result)).toMatch(/smart-lists\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.smartLists.smartListCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(actionArgs(PATH, { name: "Books" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new smart list page, shown", () => {
  it("posts the smart list to make", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {},
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Books");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Books" });
  });

  it("starts at the name, and makes the smart list and the next one on Enter", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {},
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
      loaderData: {},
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
    notFound: "Could not find the smart list!",
    error: "There was an error creating the smart list! Please try again!",
  });
});
