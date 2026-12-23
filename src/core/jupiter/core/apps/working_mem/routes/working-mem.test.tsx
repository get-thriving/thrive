// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { action, loader } from "#/core/apps/working_mem/routes/working-mem";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { PUBLISH_INTENTS, locationOf } from "#/core/testing/route-cases";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/working-mem";

describe("the working mem page", () => {
  it("loads the current working mem", async () => {
    const entry = { working_mem: { ref_id: "1" }, note: { ref_id: "2" } };
    apiClient.workingMem.workingMemLoadCurrent.mockResolvedValue({
      entry,
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({ entry });
  });

  it.each(PUBLISH_INTENTS)(
    "does %s and comes back to the page",
    async (intent, form, method, args) => {
      apiClient.publish[method].mockResolvedValue({} as never);

      const result = await action(actionArgs(PATH, { intent, ...form }));

      expect(apiClient.publish[method]).toHaveBeenCalledWith(args);
      expect(locationOf(result)).toBe(PATH);
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.publish.publishEntityActivate.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "Not yet")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          intent: "activate-publish",
          publishEntityRefId: "3",
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
