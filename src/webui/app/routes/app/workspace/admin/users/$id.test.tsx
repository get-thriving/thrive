import { screen } from "@testing-library/react";
import { UserAuthMethod, UserRole } from "@jupiter/webapi-client";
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

import * as page from "~/routes/app/workspace/admin/users/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/admin/users/bob";
const PARAMS = { id: "bob" };

describe("a user of the instance", () => {
  it("loads them", async () => {
    apiClient.admin.adminLoadUser.mockResolvedValue({
      user: { ref_id: "bob" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      user: { ref_id: "bob" },
    });
    expect(apiClient.admin.adminLoadUser).toHaveBeenCalledWith({
      ref_id: "bob",
    });
  });

  it("removes them and goes back to the users", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "admin.adminRemoveUser",
      with: { ref_id: "bob" },
      to: "/app/workspace/admin/users",
    });
  });

  it("makes them an admin and stays on them", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "promote" },
      calls: "admin.promoteToAdmin",
      with: { ref_id: "bob" },
      to: PATH,
    });
  });

  it("shows why the WebAPI would not", async () => {
    apiClient.admin.adminRemoveUser.mockRejectedValue(
      makeApiError(
        409,
        validationErrorBody("body", "An admin cannot be removed"),
      ),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "remove" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the page of a user, shown", () => {
  function showUser(summary: Record<string, unknown> = {}, rest = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/admin/users/:id",
      loaderData: {
        user: {
          summary: {
            ref_id: "bob",
            name: "Bob",
            email_address: "bob@example.com",
            role: UserRole.STANDARD,
            auth_sign_up_method: UserAuthMethod.LOCAL,
            created_time: "2026-06-01T09:00:00Z",
            ...summary,
          },
          timezone: "Europe/London",
          verified: true,
          linked_auth_methods: [UserAuthMethod.LOCAL, UserAuthMethod.GOOGLE],
          feature_flags: { habits: true, chores: false },
          workspace_name: "Bob's",
          ...rest,
        },
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("shows the user", async () => {
    showUser();

    expect(await screen.findByDisplayValue("bob@example.com")).toBeTruthy();
    expect(screen.getByDisplayValue("Email and password, Google")).toBeTruthy();
    expect(screen.getByDisplayValue("habits")).toBeTruthy();
    expect(screen.getByDisplayValue("Yes")).toBeTruthy();
  });

  it("says when the user has no features and is not verified", async () => {
    showUser({}, { verified: false, feature_flags: {} });

    expect(await screen.findByDisplayValue("None")).toBeTruthy();
    expect(screen.getByDisplayValue("No")).toBeTruthy();
  });

  it.each([
    ["Make admin", "promote"],
    ["Remove", "remove"],
  ])("does %s, once confirmed", async (button, intent) => {
    const { posts, user } = showUser();

    await user.click(await screen.findByRole("button", { name: button }));
    // The dialog is drawn in the page, which MUI then hides from assistive
    // tech, as it does all that is behind a dialog.
    expect(await screen.findByText("Careful!")).toBeTruthy();
    await user.click(
      screen
        .getAllByRole("button", { name: button, hidden: true })
        .slice(-1)[0],
    );

    await expect.poll(() => posts.last()).toEqual({ intent });
  });

  it.each(["Make admin", "Remove"])(
    "can be talked out of %s",
    async (button) => {
      const { posts, user } = showUser();

      await user.click(await screen.findByRole("button", { name: button }));
      await user.click(
        await screen.findByRole("button", { name: "Cancel", hidden: true }),
      );

      await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
      expect(posts.all).toEqual([]);
    },
  );

  it("closes a dialog on escape", async () => {
    const { posts, user } = showUser();

    for (const button of ["Make admin", "Remove"]) {
      await user.click(await screen.findByRole("button", { name: button }));
      expect(await screen.findByText("Careful!")).toBeTruthy();
      await user.keyboard("{Escape}");
      await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
    }
    expect(posts.all).toEqual([]);
  });

  it("can make the one looking an admin, but not remove them", async () => {
    showUser({ ref_id: "1" });

    expect(
      await screen.findByRole("button", { name: "Make admin" }),
    ).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Remove" })).toBeNull();
  });

  it("offers nothing for an admin", async () => {
    showUser({ role: UserRole.ADMIN });

    expect(await screen.findByDisplayValue("bob@example.com")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Make admin" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Remove" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/admin/users/:id",
    notFound: "Could not find that user!",
    error: "There was an error loading the user! Please try again!",
  });
});

describe("loading the page of a user, failing", () => {
  it("passes on what the WebAPI refused", async () => {
    apiClient.admin.adminLoadUser.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
