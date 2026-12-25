import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/publish/doc/dir/$externalId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the link to a published folder", () => {
  it("opens the folder that was shared", async () => {
    apiClient.publish.publishEntityLoadByExternalId.mockResolvedValue({
      publish_entity: { owner: "Dir:std:root" },
    } as never);

    const response = await loader(
      loaderArgs("/publish/doc/dir/ext", { externalId: "ext" }),
    );

    expect(
      apiClient.publish.publishEntityLoadByExternalId,
    ).toHaveBeenCalledWith({ external_id: "ext" });
    expect(response?.headers.get("Location")).toBe("/doc/dirtree/ext/root");
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.publish.publishEntityLoadByExternalId.mockRejectedValue(
      makeApiError(404),
    );

    await expect(
      loader(loaderArgs("/publish/doc/dir/ext", { externalId: "ext" })),
    ).rejects.toMatchObject({ status: 404 });
  });
});

describe("the redirect to a published folder, when it cannot go", () => {
  itExplainsLoadErrors(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    notFound: "Could not find published folder ext!",
    error: "There was an error loading published folder ext! Please try again!",
  });
});
