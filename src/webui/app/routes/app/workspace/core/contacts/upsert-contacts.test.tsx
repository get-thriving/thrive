// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/workspace/core/contacts/upsert-contacts";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/contacts/upsert-contacts";

describe("linking contacts to an entity", () => {
  it("links the ones named", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { owner: "Doc:std:7", contacts: " a,b " },
        calls: "contacts.contactLinkUpsert",
        with: { owner: "Doc:std:7", contact_names: ["a", "b"] },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("takes them all off with none named", async () => {
    await expectPost(action, {
      path: PATH,
      form: { owner: "Doc:std:7", contacts: "  " },
      calls: "contacts.contactLinkUpsert",
      with: { owner: "Doc:std:7", contact_names: [] },
      to: null,
    });
  });

  it("needs an owner", async () => {
    await expect(
      action(actionArgs(PATH, { owner: "", contacts: "a" })),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.contacts.contactLinkUpsert.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { owner: "Doc:std:7", contacts: "a" })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
