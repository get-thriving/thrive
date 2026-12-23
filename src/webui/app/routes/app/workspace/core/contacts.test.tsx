// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/core/contacts";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the contacts list", () => {
  it("loads the contacts that are not archived", async () => {
    apiClient.contacts.contactFind.mockResolvedValue({
      contacts: [{ ref_id: "1" }],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/core/contacts"))).toEqual({
      contacts: [{ ref_id: "1" }],
    });
    expect(apiClient.contacts.contactFind).toHaveBeenCalledWith({
      allow_archived: false,
    });
  });
});
