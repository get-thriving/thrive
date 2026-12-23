// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { HomeTabTarget } from "@jupiter/webapi-client";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";

import { action } from "~/routes/app/workspace/home/settings/tabs/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/home/settings/tabs/new";
const FORM = { target: HomeTabTarget.BIG_SCREEN, name: "Morning", icon: "☀️" };

describe("making a home tab", () => {
  it("makes it and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "home.homeTabCreate",
      with: FORM,
      returns: { new_home_tab: { ref_id: "t" } },
      to: "/app/workspace/home/settings/tabs/t",
    });
  });

  it("stays to make another", async () => {
    apiClient.home.homeTabCreate.mockResolvedValue({
      new_home_tab: { ref_id: "t" },
    } as never);
    const result = await action(
      actionArgs(PATH, { ...FORM, intent: CREATE_AND_ANOTHER_INTENT }),
    );

    expect(locationOf(result)).toMatch(
      /^\/app\/workspace\/home\/settings\/tabs\/new\?/,
    );
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.home.homeTabCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
