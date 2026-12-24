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

import * as page from "~/routes/app/workspace/admin/users/invite";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/admin/users/invite";

describe("inviting someone to the instance", () => {
  it.each([
    [" Welcome! ", " Welcome! "],
    ["  ", undefined],
  ])("makes the invite with the note %j and opens it", async (note, sent) => {
    await expectPost(page.action, {
      path: PATH,
      form: { emailAddress: "bob@example.com", note },
      calls: "admin.adminCreateInvite",
      with: { email_address: "bob@example.com", note: sent },
      returns: { new_invite: { ref_id: "i" } },
      to: "/app/workspace/admin/users/invites/i",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.admin.adminCreateInvite.mockRejectedValue(
      makeApiError(402, validationErrorBody("body", "No seats left")),
    );

    expect(
      await page.action(actionArgs(PATH, { emailAddress: "bob@example.com" })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the page that invites someone, shown", () => {
  it("invites the address given, with a note", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, { path: PATH, action: posts.action });

    await user.type(
      await screen.findByLabelText("Their email address"),
      "lin@example.com",
    );
    await user.type(screen.getByLabelText("Note (optional)"), "Welcome");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "create",
        emailAddress: "lin@example.com",
        note: "Welcome",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the invite! Please try again!",
  });
});
