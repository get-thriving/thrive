import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ADate, VacationName } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { noTagsOrContacts } from "#/core/testing/route-cases";
import { aVacation } from "#/core/apps/vacations/testing/vacation";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/vacations/routes/vacations/vacation";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the vacations page", () => {
  it("loads the vacations with their tags", async () => {
    noTagsOrContacts();
    apiClient.vacations.vacationFind.mockResolvedValue({
      entries: [{ vacation: { ref_id: "1" } }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/vacations/vacation")),
    ).toEqual({
      entries: [{ vacation: { ref_id: "1" } }],
      allTags: [],
      allContacts: [],
    });
    expect(apiClient.vacations.vacationFind).toHaveBeenCalledWith(
      expect.objectContaining({ allow_archived: false, include_tags: true }),
    );
  });
});

describe("the vacations page, shown", () => {
  const PATH = "/app/workspace/apps/vacations/vacation";
  const TAG = aTag("t", "Family");
  const CONTACT = { ref_id: "c", name: "Grace" };
  const LISBON = {
    ref_id: "l1",
    name: "Lisbon",
    lat: 38.7,
    lng: -9.1,
  };

  const ENTRIES = [
    {
      vacation: aVacation("1"),
      owner: { ref_id: "1", name: "Ada" },
      tags: [TAG],
      contacts: [],
      locations: [LISBON, { ref_id: "l2", name: "Somewhere" }],
    },
    {
      vacation: aVacation("2", {
        name: "Ski week" as VacationName,
        start_date: "2026-01-10" as ADate,
        end_date: "2026-01-17" as ADate,
      }),
      owner: { ref_id: "2", name: "Grace" },
      tags: [],
      contacts: [CONTACT],
    },
  ];

  function show(
    options: { path?: string; phone?: boolean; entries?: object[] } = {},
  ) {
    return renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATH,
      phone: options.phone,
      loaderData: {
        entries: options.entries ?? ENTRIES,
        allTags: [TAG],
        allContacts: [CONTACT],
      },
    });
  }

  it("lists the vacations, with whose they are and where", async () => {
    show();

    expect(
      (await screen.findByRole("link", { name: /By the sea/u })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/apps/vacations/vacation/1");
    expect(screen.getByRole("link", { name: /Ski week/u })).toBeTruthy();
    expect(screen.getByText("From @Grace")).toBeTruthy();
    expect(screen.getByText(/Lisbon/u)).toBeTruthy();
    expect(screen.getByText("Year 2026")).toBeTruthy();
  });

  it.each([
    ["tags", "t", /By the sea/u, /Ski week/u],
    ["contacts", "c", /Ski week/u, /By the sea/u],
  ])(
    "shows only the vacations with the %s picked",
    async (filter, refId, shown, hidden) => {
      show({ path: `${PATH}?vacations[${filter}]=${refId}` });

      expect(await screen.findByRole("link", { name: shown })).toBeTruthy();
      expect(screen.queryByRole("link", { name: hidden })).toBeNull();
    },
  );

  it("walks the calendar a year at a time", async () => {
    const { user } = show({
      entries: [
        ENTRIES[0],
        {
          ...ENTRIES[1],
          vacation: aVacation("2", {
            start_date: "2025-01-10" as ADate,
            end_date: "2025-01-17" as ADate,
          }),
        },
      ],
    });

    const previous = await screen.findByRole("button", {
      name: "Previous year",
    });
    const next = screen.getByRole("button", { name: "Next year" });
    expect(next).toBeDisabled();
    await user.click(previous);
    expect(await screen.findByText("Year 2025")).toBeTruthy();
    expect(previous).toBeDisabled();
    await user.click(next);
    expect(await screen.findByText("Year 2026")).toBeTruthy();
  });

  it("walks it a month at a time on a phone", async () => {
    const { user } = show({ phone: true });

    expect(await screen.findByText("July 2026")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Previous month" }));
    expect(await screen.findByText("June 2026")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Next month" }));
    expect(await screen.findByText("July 2026")).toBeTruthy();
  });

  it("says to make one when there are none", async () => {
    show({ entries: [] });

    expect(
      await screen.findByText(
        "There are no vacations to show. You can create a new vacation.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the vacations! Please try again!",
  });
});
