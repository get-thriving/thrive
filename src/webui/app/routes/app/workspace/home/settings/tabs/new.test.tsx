import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { HomeTabTarget } from "@jupiter/webapi-client";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";

import * as page from "~/routes/app/workspace/home/settings/tabs/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/home/settings/tabs/new";
const FORM = { target: HomeTabTarget.BIG_SCREEN, name: "Morning", icon: "☀️" };

describe("making a home tab", () => {
  it("makes it and opens it", async () => {
    await expectPost(page.action, {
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
    const result = await page.action(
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

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new tab page, shown", () => {
  it.each([
    ["Create", "create"],
    ["Create & Another", "create-and-another"],
  ])("makes a tab for the screen picked, with %s", async (button, intent) => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: null,
      action: posts.action,
    });

    await user.type(
      await screen.findByRole("textbox", { name: "Name" }),
      "Morning",
    );
    await user.click(screen.getByRole("button", { name: "Small Screen" }));
    await user.click(screen.getByRole("button", { name: button }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent,
        name: "Morning",
        target: HomeTabTarget.SMALL_SCREEN,
        icon: "",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the tab!",
    error: "There was an error creating the tab! Please try again!",
  });
});
