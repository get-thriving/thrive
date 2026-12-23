// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import {
  action,
  loader,
} from "~/routes/app/workspace/core/publish/$publishEntityId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/publish/p";
const PARAMS = { publishEntityId: "p" };

describe("the published entity page", () => {
  it("loads it, archived or not", async () => {
    apiClient.publish.publishEntityLoad.mockResolvedValue({
      publish_entity: { ref_id: "p" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      publishEntity: { ref_id: "p" },
    });
    expect(apiClient.publish.publishEntityLoad).toHaveBeenCalledWith({
      ref_id: "p",
      allow_archived: true,
    });
  });

  it("is not found for one that is not there", async () => {
    apiClient.publish.publishEntityLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["activate-publish", "publishEntityActivate"],
    ["to-draft-publish", "publishEntityToDraft"],
  ] as const)("does %s and stays on it", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent, publishEntityRefId: "p" },
      calls: `publish.${method}`,
      with: { ref_id: "p" },
      to: PATH,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.publish.publishEntityActivate.mockRejectedValue(
      makeApiError(402, validationErrorBody("body", "Needs a license")),
    );

    expect(
      await action(
        actionArgs(
          PATH,
          { intent: "activate-publish", publishEntityRefId: "p" },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
