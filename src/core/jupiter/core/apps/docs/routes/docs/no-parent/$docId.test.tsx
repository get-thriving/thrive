// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { locationOf } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/docs/routes/docs/no-parent/$docId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/docs/no-parent/10";

describe("the address of a doc without its folder", () => {
  it("goes to the doc inside its folder", async () => {
    apiClient.docs.docLoad.mockResolvedValue({
      doc: { ref_id: "10", parent_dir_ref_id: "7" },
    } as never);

    expect(locationOf(await loader(loaderArgs(PATH, { docId: "10" })))).toBe(
      "/app/workspace/apps/docs/7/doc/10",
    );
  });

  it("is not found for a doc that is not there", async () => {
    apiClient.docs.docLoad.mockRejectedValue(makeApiError(404));

    await expect(
      loader(loaderArgs(PATH, { docId: "10" })),
    ).rejects.toMatchObject({ status: 404 });
  });
});
