import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/admin";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the admin section", () => {
  it("opens for an admin", async () => {
    apiClient.admin.adminFindInvites.mockResolvedValue({
      invites: [],
    } as never);

    expect(await page.loader(loaderArgs("/app/workspace/admin"))).toEqual({});
  });

  it("is closed to one who is not an admin", async () => {
    apiClient.admin.adminFindInvites.mockRejectedValue(makeApiError(406));

    // As a place that isn't there for them, not as a failure of the server.
    await expect(
      page.loader(loaderArgs("/app/workspace/admin")),
    ).rejects.toMatchObject({ status: 404 });
  });
});

describe("the admin section, shown", () => {
  it("links its places", async () => {
    renderRoute(page, { path: "/app/workspace/admin", loaderData: {} });

    expect(await screen.findByRole("link", { name: "Users" })).toHaveAttribute(
      "href",
      "/app/workspace/admin/users",
    );
    expect(screen.getByRole("link", { name: "License" })).toHaveAttribute(
      "href",
      "/app/workspace/admin/license",
    );
  });

  it("does not check again while the admin moves about", () => {
    expect(page.shouldRevalidate({} as never)).toBe(false);
  });

  itExplainsLoadErrors(page, {
    path: "/app/workspace/admin",
    notFound: "The admin pages are only for the admins of this instance!",
    error: "There was an error loading the admin pages! Please try again!",
  });
});
