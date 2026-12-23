// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";

import { action } from "~/routes/app/workspace/core/contacts/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/contacts/new";

describe("the new contact page", () => {
  it("makes the contact and opens it", async () => {
    await expectPost(action, {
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

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, name: "Ada" }),
    );

    expect(locationOf(result)).toMatch(/contacts\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.contacts.contactCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, { name: "Ada" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
