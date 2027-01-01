import { NamedEntityTag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import * as page from "#/core/apps/initiatives/routes/initiatives/add";
import {
  aGymEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { renderRoute } from "#/core/testing/render";
import { loaderArgs } from "#/core/testing/route-args";
import { itExplainsLoadErrors } from "#/core/testing/route-page";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/initiatives/add";

describe("the page to add something to an initiative", () => {
  it("loads what it is, the initiatives, and where it is already", async () => {
    const { measure, habit } = aGymEntry();
    apiClient.habits.habitLoad.mockResolvedValue({ habit } as never);
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [{ initiative: { ref_id: "1" } }],
    } as never);
    apiClient.initiatives.initiativeMeasureFindForSubject.mockResolvedValue({
      entries: [{ measure: { measure } }],
    } as never);

    expect(
      await page.loader(loaderArgs(`${PATH}?subject=Habit:std:22`)),
    ).toEqual({
      subject: { tag: NamedEntityTag.HABIT, refId: "22" },
      name: "Go to the gym",
      entries: [{ initiative: { ref_id: "1" } }],
      measures: [measure],
    });
  });

  it("is not found for what is not there", async () => {
    apiClient.habits.habitLoad.mockRejectedValue(makeApiError(404));
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [],
    } as never);
    apiClient.initiatives.initiativeMeasureFindForSubject.mockResolvedValue({
      entries: [],
    } as never);

    await expect(
      page.loader(loaderArgs(`${PATH}?subject=Habit:std:22`)),
    ).rejects.toMatchObject({ status: 404 });
  });

  it.each(["", "?subject=Journal:std:1", "?subject=nothing"])(
    "is a bad request with %o",
    async (query) => {
      await expect(
        page.loader(loaderArgs(`${PATH}${query}`)),
      ).rejects.toMatchObject({ status: 400 });
    },
  );

  it("says what is added and offers the initiatives", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: {
        subject: { tag: NamedEntityTag.HABIT, refId: "22" },
        name: "Go to the gym",
        entries: [anInitiativeFound(anInitiative("1", "Health"))],
        measures: [],
      },
    });

    expect(await screen.findByText("Go to the gym")).toBeTruthy();
    expect(screen.getByRole("link", { name: /Health/u })).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find what to add to an initiative!",
    error:
      "There was an error finding the initiatives to add to! Please try again!",
  });
});
