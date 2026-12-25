import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { TravelWishName } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { noTagsOrContacts } from "#/core/testing/route-cases";
import { aTravelWish } from "#/core/apps/vacations/testing/vacation";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/vacations/routes/vacations/wish-list";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the wish list", () => {
  it("loads the wishes with their tags", async () => {
    noTagsOrContacts();
    apiClient.vacations.travelWishFind.mockResolvedValue({
      entries: [{ travel_wish: { ref_id: "1" } }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/vacations/wish-list")),
    ).toEqual({
      entries: [{ travel_wish: { ref_id: "1" } }],
      allTags: [],
      allContacts: [],
    });
    expect(apiClient.vacations.travelWishFind).toHaveBeenCalledWith({
      allow_archived: false,
      include_tags: true,
    });
  });
});

describe("the travel wishlist page, shown", () => {
  const PATH = "/app/workspace/apps/vacations/wish-list";
  const TAG = aTag("t", "Family");
  const CONTACT = { ref_id: "c", name: "Grace" };
  const ENTRIES = [
    {
      travel_wish: aTravelWish("1"),
      owner: { ref_id: "1", name: "Ada" },
      tags: [TAG],
      contacts: [],
      locations: [
        { ref_id: "l1", name: "Lisbon", lat: 38.7, lng: -9.1 },
        { ref_id: "l2", name: "Somewhere" },
      ],
    },
    {
      travel_wish: aTravelWish("2", { name: "See Kyoto" as TravelWishName }),
      owner: { ref_id: "2", name: "Grace" },
      tags: [],
      contacts: [CONTACT],
    },
  ];

  function show(options: { path?: string; entries?: object[] } = {}) {
    return renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATH,
      loaderData: {
        entries: options.entries ?? ENTRIES,
        allTags: [TAG],
        allContacts: [CONTACT],
      },
    });
  }

  it("lists the wishes, with whose they are and where", async () => {
    show();

    expect(
      (await screen.findByRole("link", { name: /See Lisbon/u })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/apps/vacations/wish-list/1");
    expect(screen.getByRole("link", { name: /See Kyoto/u })).toBeTruthy();
    expect(screen.getByText("From @Grace")).toBeTruthy();
    expect(screen.getByText(/Somewhere/u)).toBeTruthy();
  });

  it.each([
    ["tags", "t", /See Lisbon/u, /See Kyoto/u],
    ["contacts", "c", /See Kyoto/u, /See Lisbon/u],
  ])(
    "shows only the wishes with the %s picked",
    async (filter, refId, shown, hidden) => {
      show({ path: `${PATH}?wish-list[${filter}]=${refId}` });

      expect(await screen.findByRole("link", { name: shown })).toBeTruthy();
      expect(screen.queryByRole("link", { name: hidden })).toBeNull();
    },
  );

  it("says to add one when there are none", async () => {
    show({ entries: [] });

    expect(
      await screen.findByText(
        "There are no travel wishes to show. You can add a place you'd like to visit.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the travel wishlist! Please try again!",
  });
});
