import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/mutation-history/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/mutation-history/m";
const PARAMS = { id: "m" };

describe("one change in the history", () => {
  it("loads what it did to each entity", async () => {
    apiClient.infra.getMutationEntityEvents.mockResolvedValue({
      mutation_name: "ChoreCreateUseCase",
      entries: [{ entity_ref_id: "c" }],
      users: [{ ref_id: "ada" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      mutationName: "ChoreCreateUseCase",
      entries: [{ entity_ref_id: "c" }],
      users: [{ ref_id: "ada" }],
    });
    expect(apiClient.infra.getMutationEntityEvents).toHaveBeenCalledWith({
      mutation_id: "m",
    });
  });

  it("is not found for a change that is not there", async () => {
    apiClient.infra.getMutationEntityEvents.mockRejectedValue(
      makeApiError(404),
    );

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("a mutation's entity events, shown", () => {
  it("says what it did to which entity, and by whom", async () => {
    renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/mutation-history/:id",
      loaderData: {
        mutationName: "HabitCreateUseCase",
        entries: [
          {
            entity_name: "Walk",
            event_kind: "Created",
            event_name: "Created",
            timestamp: "2026-06-14T09:00:00Z",
            source: "web",
            user_ref_id: "u1",
            entity_version: 1,
            data: "{}",
          },
        ],
        users: [{ ref_id: "u1", name: "Ann" }],
      },
    });

    expect(
      (await screen.findByText("Ann")).parentElement?.textContent,
    ).toContain("Ann created Walk");
  });

  it("says when it did nothing", async () => {
    renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/mutation-history/:id",
      loaderData: {
        mutationName: "HabitCreateUseCase",
        entries: [],
        users: [],
      },
    });

    expect(
      await screen.findByText("No entity events found for this mutation."),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/mutation-history/:id",
    notFound: "Could not find mutation #m!",
    error: "There was an error loading mutation #m! Please try again!",
  });
});
