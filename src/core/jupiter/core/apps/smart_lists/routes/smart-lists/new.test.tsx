// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action } from "#/core/apps/smart_lists/routes/smart-lists/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/smart-lists/new";

describe("the new smart list page", () => {
  it("makes the list and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: { name: "Books", icon: "📚" },
      calls: "smartLists.smartListCreate",
      with: { name: "Books", icon: "📚" },
      returns: { new_smart_list: { ref_id: "1" } },
      to: "/app/workspace/apps/smart-lists/1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.smartLists.smartListCreate.mockResolvedValue({
      new_smart_list: { ref_id: "1" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, name: "Books" }),
    );

    expect(locationOf(result)).toMatch(/smart-lists\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.smartLists.smartListCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, { name: "Books" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
