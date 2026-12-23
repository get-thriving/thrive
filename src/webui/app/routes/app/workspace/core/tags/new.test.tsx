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

import { action } from "~/routes/app/workspace/core/tags/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/tags/new";

describe("the new tag page", () => {
  it("makes the tag and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: { name: "home" },
      calls: "tags.tagCreate",
      with: { name: "home" },
      returns: { new_tag: { ref_id: "1" } },
      to: "/app/workspace/core/tags/1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.tags.tagCreate.mockResolvedValue({
      new_tag: { ref_id: "1" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, name: "home" }),
    );

    expect(locationOf(result)).toMatch(/tags\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.tags.tagCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, { name: "home" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
