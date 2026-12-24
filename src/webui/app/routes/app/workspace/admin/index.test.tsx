import { describe, expect, it, vi } from "vitest";
import { renderWithProviders } from "@jupiter/core/testing/render";
import { locationOf } from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/workspace/admin/index";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the admin section's front page", () => {
  it("opens the users", async () => {
    expect(locationOf(await page.loader())).toBe("/app/workspace/admin/users");
  });
});

describe("the admin section's front page, shown", () => {
  it("shows nothing of its own", async () => {
    const { container } = renderWithProviders(<page.default />);

    expect(container.textContent).toBe("");
  });
});
