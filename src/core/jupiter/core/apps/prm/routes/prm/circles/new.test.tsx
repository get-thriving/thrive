import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/prm/routes/prm/circles/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/circles/new";

describe("the new circle page", () => {
  it("makes the circle and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: { name: "Family" },
      calls: "prm.circleCreate",
      with: { name: "Family" },
      returns: { new_circle: { ref_id: "c1" } },
      to: "/app/workspace/apps/prm/circles/c1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.prm.circleCreate.mockResolvedValue({
      new_circle: { ref_id: "c1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, name: "Family" }),
    );

    expect(locationOf(result)).toMatch(/circles\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.prm.circleCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(actionArgs(PATH, { name: "Family" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new circle page, shown", () => {
  it("posts the circle to make", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {},
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Family");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Family" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the circle!",
    error: "There was an error creating the circle! Please try again!",
  });
});
