// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  PUBLISH_INTENTS,
  locationOf,
  noTagsOrContacts,
} from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/vacations/routes/vacations/vacation/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/vacations/vacation/5";
const PARAMS = { id: "5" };

describe("the vacation page", () => {
  it("loads the vacation, its note and its time block", async () => {
    noTagsOrContacts();
    apiClient.vacations.vacationLoad.mockResolvedValue({
      vacation: { ref_id: "5" },
      note: { ref_id: "6" },
      time_event_block: { ref_id: "7" },
      tags: [],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      vacation: { ref_id: "5" },
      note: { ref_id: "6" },
      timeEventBlock: { ref_id: "7" },
      publishEntity: null,
      accessStatus: null,
    });
  });

  it("is not found for a vacation that is not there", async () => {
    noTagsOrContacts();
    apiClient.vacations.vacationLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the name and the dates", async () => {
    apiClient.vacations.vacationUpdate.mockResolvedValue({} as never);

    const result = await action(
      actionArgs(
        PATH,
        {
          intent: "update",
          name: "Lisbon",
          startDate: "2026-07-01",
          endDate: "2026-07-08",
        },
        PARAMS,
      ),
    );

    expect(apiClient.vacations.vacationUpdate).toHaveBeenCalledWith({
      ref_id: "5",
      name: { should_change: true, value: "Lisbon" },
      start_date: { should_change: true, value: "2026-07-01" },
      end_date: { should_change: true, value: "2026-07-08" },
    });
    expect(locationOf(result)).toBe("/app/workspace/apps/vacations/vacation");
  });

  it("adds a note", async () => {
    apiClient.notes.noteCreate.mockResolvedValue({} as never);

    const result = await action(
      actionArgs(PATH, { intent: "create-note" }, PARAMS),
    );

    expect(apiClient.notes.noteCreate).toHaveBeenCalledWith({
      owner: "Vacation:std:5",
      content: [],
    });
    expect(locationOf(result)).toBe(PATH);
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)("does %s", async (intent, verb) => {
    const method = `vacation${verb}` as const;
    apiClient.vacations[method].mockResolvedValue({} as never);

    const result = await action(actionArgs(PATH, { intent }, PARAMS));

    expect(apiClient.vacations[method]).toHaveBeenCalledWith({ ref_id: "5" });
    expect(locationOf(result)).toBe("/app/workspace/apps/vacations/vacation");
  });

  it.each(PUBLISH_INTENTS)("does %s", async (intent, form, method, args) => {
    apiClient.publish[method].mockResolvedValue({} as never);

    const result = await action(actionArgs(PATH, { intent, ...form }, PARAMS));

    expect(apiClient.publish[method]).toHaveBeenCalledWith(args);
    expect(locationOf(result)).toBe(PATH);
  });
});
