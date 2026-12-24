import { screen } from "@testing-library/react";
import { InviteStatus } from "@jupiter/webapi-client";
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

import * as page from "~/routes/app/workspace/admin/users/invites/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { webUiUrl: "https://app.example.com//" },
}));

const PATH = "/app/workspace/admin/users/invites/i";
const PARAMS = { id: "i" };

describe("an invite to the instance", () => {
  it("loads it with the link to send", async () => {
    apiClient.admin.adminLoadInvite.mockResolvedValue({
      invite: { ref_id: "i", external_id: "a b&c" },
      invite_path: "/app/lifecycle/init/local/create-user-invite",
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      invite: { ref_id: "i", external_id: "a b&c" },
      inviteLink:
        "https://app.example.com/app/lifecycle/init/local/create-user-invite?invite=a%20b%26c",
    });
  });

  it("revokes it and stays on it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "revoke" },
      calls: "admin.adminRevokeInvite",
      with: { ref_id: "i" },
      to: PATH,
    });
  });

  it("is not found for an invite that is not there", async () => {
    apiClient.admin.adminLoadInvite.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the page of an invite, shown", () => {
  function showInvite(invite: Record<string, unknown> = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/admin/users/invites/:id",
      loaderData: {
        invite: {
          ref_id: "i",
          email_address: "lin@example.com",
          status: InviteStatus.PENDING,
          created_time: "2026-06-01T09:00:00Z",
          expires_time: "2026-06-08T09:00:00Z",
          note: "Welcome",
          ...invite,
        },
        inviteLink: "https://thrive.example/invite/abc",
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("shows a pending invite's link, and copies it", async () => {
    const { user } = showInvite();

    expect(
      await screen.findByDisplayValue("https://thrive.example/invite/abc"),
    ).toBeTruthy();
    expect(screen.getByDisplayValue("Welcome")).toBeTruthy();
    const writeText = vi.spyOn(navigator.clipboard, "writeText");
    await user.click(screen.getByRole("button", { name: "Copy link" }));

    expect(writeText).toHaveBeenCalledWith("https://thrive.example/invite/abc");
    expect(await screen.findByRole("button", { name: "Copied" })).toBeTruthy();
  });

  it("selects the link on focusing it", async () => {
    const { user } = showInvite();

    const link = (await screen.findByDisplayValue(
      "https://thrive.example/invite/abc",
    )) as HTMLInputElement;
    await user.click(link);

    expect(link.selectionStart).toBe(0);
  });

  it("revokes the invite once confirmed, or not", async () => {
    const { posts, user } = showInvite();

    await user.click(await screen.findByRole("button", { name: "Revoke" }));
    await user.click(
      await screen.findByRole("button", { name: "Cancel", hidden: true }),
    );
    await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Revoke" }));
    expect(await screen.findByText("Careful!")).toBeTruthy();
    await user.click(
      screen
        .getAllByRole("button", { name: "Revoke", hidden: true })
        .slice(-1)[0],
    );

    await expect.poll(() => posts.all).toEqual([{ intent: "revoke" }]);
  });

  it("closes the dialog on escape", async () => {
    const { posts, user } = showInvite();

    await user.click(await screen.findByRole("button", { name: "Revoke" }));
    expect(await screen.findByText("Careful!")).toBeTruthy();
    await user.keyboard("{Escape}");

    await expect.poll(() => screen.queryByText("Careful!")).toBeNull();
    expect(posts.all).toEqual([]);
  });

  it("offers nothing for a used invite with no note", async () => {
    showInvite({ status: InviteStatus.USED, note: null });

    expect(await screen.findByDisplayValue("lin@example.com")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Revoke" })).toBeNull();
    expect(screen.queryByLabelText("Note")).toBeNull();
    expect(screen.queryByLabelText("Invite link")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/admin/users/invites/:id",
    notFound: "Could not find that invite!",
    error: "There was an error loading the invite! Please try again!",
  });
});

describe("revoking an invite, failing", () => {
  it("shows what the WebAPI refused", async () => {
    apiClient.admin.adminRevokeInvite.mockRejectedValue(
      makeApiError(422, validationErrorBody("ref_id", "Used already")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "revoke" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
