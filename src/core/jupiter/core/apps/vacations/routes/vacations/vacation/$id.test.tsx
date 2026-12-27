import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { EntityLink } from "@jupiter/webapi-client";
import { AccessLevel, WorkspaceFeature } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  PUBLISH_INTENTS,
  locationOf,
  noTagsOrContacts,
} from "#/core/testing/route-cases";
import { aVacation } from "#/core/apps/vacations/testing/vacation";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aFullDaysBlock } from "#/core/common/sub/time_events/testing/full-days-entry";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/vacations/routes/vacations/vacation/$id";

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
      contacts: [],
      locations: [],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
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

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    [
      { row: "name", name: "Lisbon" },
      {
        name: { should_change: true, value: "Lisbon" },
        start_date: { should_change: false },
        end_date: { should_change: false },
      },
    ],
    [
      { row: "dates", startDate: "2026-07-01", endDate: "2026-07-08" },
      {
        name: { should_change: false },
        start_date: { should_change: true, value: "2026-07-01" },
        end_date: { should_change: true, value: "2026-07-08" },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.vacations.vacationUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.vacations.vacationUpdate).toHaveBeenCalledWith({
      ref_id: "5",
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.vacations.vacationUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("end_date", "Too early")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          {
            intent: "row",
            row: "dates",
            startDate: "2026-07-08",
            endDate: "2026-07-01",
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("adds a note", async () => {
    apiClient.notes.noteCreate.mockResolvedValue({} as never);

    const result = await page.action(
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

    const result = await page.action(actionArgs(PATH, { intent }, PARAMS));

    expect(apiClient.vacations[method]).toHaveBeenCalledWith({ ref_id: "5" });
    expect(locationOf(result)).toBe("/app/workspace/apps/vacations/vacation");
  });

  it.each(PUBLISH_INTENTS)("does %s", async (intent, form, method, args) => {
    apiClient.publish[method].mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent, ...form }, PARAMS),
    );

    expect(apiClient.publish[method]).toHaveBeenCalledWith(args);
    expect(locationOf(result)).toBe(PATH);
  });
});

describe("the vacation page, shown", () => {
  const PATTERN = "/app/workspace/apps/vacations/vacation/:id";
  const SEA = aVacation("5");

  function show(
    options: { loaded?: object; without?: WorkspaceFeature[] } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        vacation: SEA,
        note: null,
        timeEventBlock: aFullDaysBlock({
          owner: "Vacation:std:5" as EntityLink,
        }),
        tags: [],
        contacts: [],
        locations: [],
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Vacation:std:5"),
        allTags: [],
        allContacts: [],
        ...options.loaded,
      },
      action: posts.action,
      topLevelInfo:
        options.without === undefined
          ? {}
          : { workspace: aWorkspace(options.without) },
    });
    return { ...rendered, posts };
  }

  it("shows the vacation and saves its name as a row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("By the sea");
    expect(screen.getByText("Time Events")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Lisbon{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Lisbon" });
  });

  it("offers a note when there is none", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-note" });
  });

  it("shows the note there is", async () => {
    show({ loaded: { note: aNote() } });

    expect(await screen.findByText(/Walk at dawn/u)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Create Note" })).toBeNull();
  });

  it("changes nothing for someone who may only read it", async () => {
    show({
      loaded: {
        accessStatus: anAccessStatus("Vacation:std:5", AccessLevel.READER),
      },
    });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  it("leaves out the time events when there is no schedule", async () => {
    show({ without: [WorkspaceFeature.SCHEDULE] });

    await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByText("Time Events")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find vacation #5!",
    error: "There was an error loading vacation #5! Please try again!",
  });
});
