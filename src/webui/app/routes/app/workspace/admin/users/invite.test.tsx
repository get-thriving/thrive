// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/workspace/admin/users/invite";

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
    await expectPost(action, {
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
      await action(actionArgs(PATH, { emailAddress: "bob@example.com" })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
