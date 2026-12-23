// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/mutation-history/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/mutation-history/m";
const PARAMS = { id: "m" };

describe("one change in the history", () => {
  it("loads what it did to each entity", async () => {
    apiClient.infra.getMutationEntityEvents.mockResolvedValue({
      mutation_name: "ChoreCreateUseCase",
      entries: [{ entity_ref_id: "c" }],
      users: [{ ref_id: "ada" }],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      mutationName: "ChoreCreateUseCase",
      entries: [{ entity_ref_id: "c" }],
      users: [{ ref_id: "ada" }],
    });
    expect(apiClient.infra.getMutationEntityEvents).toHaveBeenCalledWith({
      mutation_id: "m",
    });
  });

  it("is not found for a change that is not there", async () => {
    apiClient.infra.getMutationEntityEvents.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
