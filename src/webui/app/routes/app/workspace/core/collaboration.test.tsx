import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  aGrant,
  anInvite,
  aRequest,
} from "@jupiter/core/common/sub/access/testing/collaboration";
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

import * as page from "~/routes/app/workspace/core/collaboration";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/collaboration";

describe("the collaboration page", () => {
  it("loads the invites, the grants both ways and the requests", async () => {
    apiClient.application.findCollaborations.mockResolvedValue({
      invites: [{ ref_id: "i" }],
      shared_with_me: [{ ref_id: "g1" }],
      shared_by_me: [{ ref_id: "g2" }],
      incoming_requests: [{ ref_id: "r1" }],
      outgoing_requests: [{ ref_id: "r2" }],
      users: [{ ref_id: "bob" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      invites: [{ ref_id: "i" }],
      sharedWithMe: [{ ref_id: "g1" }],
      sharedByMe: [{ ref_id: "g2" }],
      incomingRequests: [{ ref_id: "r1" }],
      outgoingRequests: [{ ref_id: "r2" }],
      users: [{ ref_id: "bob" }],
    });
    expect(apiClient.application.findCollaborations).toHaveBeenCalledWith({
      allow_archived: false,
    });
  });

  it.each([
    [
      "acknowledge-invite",
      "accessInviteRefId",
      "acknowledgeAccessInvite",
      "access_invite_ref_id",
    ],
    [
      "cancel-invite",
      "accessInviteRefId",
      "cancelAccessInvite",
      "access_invite_ref_id",
    ],
    [
      "accept",
      "accessRequestRefId",
      "acceptAccessToEntity",
      "access_request_ref_id",
    ],
    [
      "reject",
      "accessRequestRefId",
      "rejectAccessToEntity",
      "access_request_ref_id",
    ],
  ])("does %s and stays on the page", async (intent, field, method, wire) => {
    expect(
      await expectPost(page.action, {
        path: PATH,
        form: { intent, [field]: "5" },
        calls: `application.${method}`,
        with: { [wire]: "5" },
        to: null,
      }),
    ).toEqual({ ok: true });
  });

  it("refuses a form that does not say which", async () => {
    await expect(
      page.action(
        actionArgs(PATH, { intent: "accept", accessRequestRefId: "" }),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.acceptAccessToEntity.mockRejectedValue(
      makeApiError(409, validationErrorBody("body", "Already accepted")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "accept", accessRequestRefId: "5" }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the collaboration page, shown", () => {
  const BOB = anInvite().subject;
  const CAROL = {
    ref_id: "5",
    name: "Carol",
    email_address: "carol@example.com",
  };

  function showCollaboration(rest: Record<string, unknown> = {}) {
    const posts = recordPosts({ ok: true });
    const rendered = renderRoute(page, {
      path: PATH,
      loaderData: {
        invites: [anInvite()],
        sharedWithMe: [aGrant("60")],
        sharedByMe: [{ ...aGrant("61"), subject: CAROL }],
        incomingRequests: [aRequest("50")],
        outgoingRequests: [{ ...aRequest("51"), subject: CAROL }],
        users: [BOB, CAROL],
        ...rest,
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("counts what waits on one in the tabs, and acknowledges an invite", async () => {
    const { posts, user } = showCollaboration();

    expect(
      await screen.findByRole("tab", { name: "Invites (1)" }),
    ).toBeTruthy();
    expect(screen.getByRole("tab", { name: "Asked of you (1)" })).toBeTruthy();
    expect(screen.getByRole("tab", { name: "Asking (1)" })).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Mark done" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "acknowledge-invite",
        accessInviteRefId: "40",
      });
  });

  it("cancels an invite", async () => {
    const { posts, user } = showCollaboration();

    await user.click(
      await screen.findByRole("button", { name: "Mark not done" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "cancel-invite",
        accessInviteRefId: "40",
      });
  });

  it.each([
    ["Mark done", "accept"],
    ["Mark not done", "reject"],
  ])("answers a request with %s", async (button, intent) => {
    const { posts, user } = showCollaboration();

    await user.click(await screen.findByRole("tab", { name: /Asked of you/u }));
    await user.click(await screen.findByRole("button", { name: button }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent,
        accessRequestRefId: "50",
      });
  });

  it.each([
    [/Asking/u, "/app/workspace/core/collaboration/requests/from-me/51"],
    [/Shared with you/u, "/app/workspace/core/collaboration/grants/to-me/60"],
    [/Shared by you/u, "/app/workspace/core/collaboration/grants/from-me/61"],
  ])("lists what is in %s", async (tab, href) => {
    const { user } = showCollaboration();

    await user.click(await screen.findByRole("tab", { name: tab }));

    await expect
      .poll(() =>
        screen
          .queryAllByRole("link")
          .map((link) => link.getAttribute("href")?.split("?")[0]),
      )
      .toContain(href);
  });

  it("shows only what is with the people picked", async () => {
    const { user } = showCollaboration();

    await user.click(
      await screen.findByRole("tab", { name: /Shared by you/u }),
    );
    await user.click(screen.getByRole("combobox", { name: "Person" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", { name: /Bob/u }),
    );

    expect(await screen.findByText("Nothing Shared By You")).toBeTruthy();
  });

  it.each([
    ["Invites", "No Invites"],
    ["Asked of you", "No Incoming Requests"],
    ["Asking", "No Outgoing Requests"],
    ["Shared with you", "Nothing Shared With You"],
    ["Shared by you", "Nothing Shared By You"],
  ])("says when there is nothing in %s", async (tab, says) => {
    const { user } = showCollaboration({
      invites: [],
      sharedWithMe: [],
      sharedByMe: [],
      incomingRequests: [],
      outgoingRequests: [],
    });

    await user.click(await screen.findByRole("tab", { name: tab }));

    expect(await screen.findByText(says)).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading collaborations! Please try again!",
  });
});
