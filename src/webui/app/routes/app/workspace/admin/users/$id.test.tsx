// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/admin/users/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/admin/users/bob";
const PARAMS = { id: "bob" };

describe("a user of the instance", () => {
  it("loads them", async () => {
    apiClient.admin.adminLoadUser.mockResolvedValue({
      user: { ref_id: "bob" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      user: { ref_id: "bob" },
    });
    expect(apiClient.admin.adminLoadUser).toHaveBeenCalledWith({
      ref_id: "bob",
    });
  });

  it("removes them and goes back to the users", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "admin.adminRemoveUser",
      with: { ref_id: "bob" },
      to: "/app/workspace/admin/users",
    });
  });

  it("makes them an admin and stays on them", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "promote" },
      calls: "admin.promoteToAdmin",
      with: { ref_id: "bob" },
      to: PATH,
    });
  });

  it("shows why the WebAPI would not", async () => {
    apiClient.admin.adminRemoveUser.mockRejectedValue(
      makeApiError(
        409,
        validationErrorBody("body", "An admin cannot be removed"),
      ),
    );

    expect(
      await action(actionArgs(PATH, { intent: "remove" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
