// @vitest-environment node
import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/mutation-history";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/mutation-history";

describe("the history of changes", () => {
  beforeEach(() => {
    apiClient.infra.getMutationInvocationHistory.mockResolvedValue({
      entries: [{ mutation_id: "m" }],
      users: [{ ref_id: "ada" }],
      total_cnt: 41,
      page_size: 20,
    } as never);
  });

  it("loads the first page", async () => {
    expect(await loader(loaderArgs(PATH))).toEqual({
      entries: [{ mutation_id: "m" }],
      users: [{ ref_id: "ada" }],
      totalCnt: 41,
      pageSize: 20,
    });
    expect(apiClient.infra.getMutationInvocationHistory).toHaveBeenCalledWith({
      retrieve_offset: undefined,
      retrieve_limit: undefined,
    });
  });

  it("loads the page asked for", async () => {
    await loader(loaderArgs(`${PATH}?offset=20&limit=20`));

    expect(apiClient.infra.getMutationInvocationHistory).toHaveBeenCalledWith({
      retrieve_offset: 20,
      retrieve_limit: 20,
    });
  });
});
