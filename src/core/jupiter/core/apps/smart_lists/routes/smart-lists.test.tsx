// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader } from "#/core/apps/smart_lists/routes/smart-lists";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

vi.mock("#/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/apps/smart-lists";

function aList(refId: string, ownerRefId: string) {
  return { smart_list: { ref_id: refId }, owner: { ref_id: ownerRefId } };
}

describe("the smart lists page", () => {
  it("loads the lists and their tags", async () => {
    const entries = [aList("1", "bob")];
    apiClient.smartLists.smartListFind.mockResolvedValue({ entries } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({ entries, allTags: [] });
  });

  it("opens the user's own first list, else the first one", async () => {
    const entries = [aList("1", "bob"), aList("2", "ada")];
    apiClient.smartLists.smartListFind.mockResolvedValue({ entries } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBe(`${PATH}/2`);
    expect(pick("2026-06-15" as never, "carol")).toBe(`${PATH}/1`);
  });

  it("opens nothing when there are no lists", async () => {
    apiClient.smartLists.smartListFind.mockResolvedValue({
      entries: [],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBeUndefined();
  });
});
