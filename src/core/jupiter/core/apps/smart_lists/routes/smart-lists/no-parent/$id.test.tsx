// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { locationOf } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/smart_lists/routes/smart-lists/no-parent/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the address of an item without its list", () => {
  it("goes to the item inside its list", async () => {
    apiClient.smartLists.smartListItemLoad.mockResolvedValue({
      item: { ref_id: "5", smart_list_ref_id: "1" },
    } as never);

    const result = await loader(
      loaderArgs("/app/workspace/apps/smart-lists/no-parent/5", { id: "5" }),
    );

    expect(locationOf(result)).toBe("/app/workspace/apps/smart-lists/1/5");
  });

  it("is not found for an item that is not there", async () => {
    apiClient.smartLists.smartListItemLoad.mockRejectedValue(makeApiError(404));

    await expect(
      loader(
        loaderArgs("/app/workspace/apps/smart-lists/no-parent/5", { id: "5" }),
      ),
    ).rejects.toMatchObject({ status: 404 });
  });
});
