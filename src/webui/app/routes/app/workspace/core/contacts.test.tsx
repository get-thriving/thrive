import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/core/contacts";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the contacts list", () => {
  it("loads the contacts that are not archived", async () => {
    apiClient.contacts.contactFind.mockResolvedValue({
      contacts: [{ ref_id: "1" }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/core/contacts")),
    ).toEqual({
      contacts: [{ ref_id: "1" }],
    });
    expect(apiClient.contacts.contactFind).toHaveBeenCalledWith({
      allow_archived: false,
    });
  });
});

describe("the contacts list, shown", () => {
  it("lists the contacts by name", async () => {
    renderRoute(page, {
      path: "/app/workspace/core/contacts",
      loaderData: {
        contacts: [
          { ref_id: "2", name: "work" },
          { ref_id: "1", name: "home" },
        ],
      },
    });

    const links = await screen.findAllByRole("link", {
      name: /^(home|work)$/u,
    });
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/app/workspace/core/contacts/1",
      "/app/workspace/core/contacts/2",
    ]);
  });

  it("says when there are none", async () => {
    renderRoute(page, {
      path: "/app/workspace/core/contacts",
      loaderData: { contacts: [] },
    });

    expect(await screen.findByText("No Contacts")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: "/app/workspace/core/contacts",
    error: "There was an error loading the contacts! Please try again!",
  });
});
