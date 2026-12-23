// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/admin/license";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/admin/license";

describe("the instance's license page", () => {
  it("loads what the instance is licensed for", async () => {
    apiClient.admin.adminLoadLicenseInfo.mockResolvedValue({
      seats_used: 3,
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({ seats_used: 3 });
  });

  it("is closed to one who is not an admin", async () => {
    apiClient.admin.adminLoadLicenseInfo.mockRejectedValue(makeApiError(406));

    await expect(loader(loaderArgs(PATH))).rejects.toMatchObject({
      status: 403,
    });
  });

  it("uploads a license and reloads what the whole app knows", async () => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "upload", token: "lic.sig" },
      calls: "license.uploadLicense",
      with: { token: "lic.sig" },
      to: "/app/workspace/admin/license?invalidateTopLevel=true",
    });
  });

  it("shows why a license was refused", async () => {
    apiClient.license.uploadLicense.mockRejectedValue(
      makeApiError(422, validationErrorBody("token", "Not signed by us")),
    );

    expect(
      await action(actionArgs(PATH, { intent: "upload", token: "forged" })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
