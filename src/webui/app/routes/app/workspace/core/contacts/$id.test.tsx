// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/core/contacts/$id";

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

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      contact: { ref_id: "1" },
    });
    expect(apiClient.contacts.contactLoad).toHaveBeenCalledWith({
      ref_id: "1",
      allow_archived: true,
    });
  });

  it("is not found for a contact that is not there", async () => {
    apiClient.contacts.contactLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the contact and stays on it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Ada" },
      calls: "contacts.contactUpdate",
      with: { ref_id: "1", name: { should_change: true, value: "Ada" } },
      to: PATH,
    });
  });

  it("archives the contact and goes back to the list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "contacts.contactArchive",
      with: { ref_id: "1" },
      to: "/app/workspace/core/contacts",
    });
  });

  it("removes the contact and goes back to the list", async () => {
    await expectPost(action, {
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
      action(actionArgs(PATH, { intent: "fly" }, PARAMS)),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.contacts.contactUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Taken")),
    );

    expect(
      await action(actionArgs(PATH, { intent: "update", name: "Ada" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
