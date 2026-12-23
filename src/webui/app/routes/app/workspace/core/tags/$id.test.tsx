// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/core/tags/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/tags/1";
const PARAMS = { id: "1" };

describe("the tag page", () => {
  it("loads the tag, archived or not", async () => {
    apiClient.tags.tagLoad.mockResolvedValue({
      tag: { ref_id: "1" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      tag: { ref_id: "1" },
    });
    expect(apiClient.tags.tagLoad).toHaveBeenCalledWith({
      ref_id: "1",
      allow_archived: true,
    });
  });

  it("is not found for a tag that is not there", async () => {
    apiClient.tags.tagLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the tag and stays on it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "home" },
      calls: "tags.tagUpdate",
      with: { ref_id: "1", name: { should_change: true, value: "home" } },
      to: PATH,
    });
  });

  it("archives the tag and goes back to the list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "tags.tagArchive",
      with: { ref_id: "1" },
      to: "/app/workspace/core/tags",
    });
  });

  it("removes the tag and goes back to the list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "tags.tagRemove",
      with: { ref_id: "1" },
      to: "/app/workspace/core/tags",
    });
  });

  it("refuses an intent it does not know", async () => {
    await expect(
      action(actionArgs(PATH, { intent: "fly" }, PARAMS)),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.tags.tagUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Taken")),
    );

    expect(
      await action(
        actionArgs(PATH, { intent: "update", name: "home" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
