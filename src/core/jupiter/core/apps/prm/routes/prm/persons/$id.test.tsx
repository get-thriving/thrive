import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type {
  EntityId,
  EntityLink,
  InboxTaskName,
  OccasionName,
} from "@jupiter/webapi-client";
import {
  InboxTaskStatus,
  WorkspaceFeature,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, publishPosts } from "#/core/testing/route-cases";
import { anOccasion, aPerson } from "#/core/apps/prm/testing/prm";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import {
  PERSON_CATCH_UP,
  PERSON_OCCASION,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aFullDaysBlock } from "#/core/common/sub/time_events/testing/full-days-entry";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/prm/routes/prm/persons/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/persons/1";
const PARAMS = { id: "1" };
const PERSONS = "/app/workspace/apps/prm/persons";

describe("the person page", () => {
  it("loads the person and the pages of their tasks asked for", async () => {
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.prm.personLoad.mockResolvedValue({
      person: { ref_id: "1" },
      circles: [],
      circle_ref_ids: [],
      occasions: [],
      catch_up_tasks: [],
      occasion_tasks: [],
      tags: [],
    } as never);
    apiClient.prm.circleFind.mockResolvedValue({ circles: [] } as never);
    apiClient.prm.personLoadSettings.mockResolvedValue({
      max_circles_per_person: 3,
    } as never);

    const data = await page.loader(
      loaderArgs(
        `${PATH}?catchUpTasksRetrieveOffset=10&occasionTasksRetrieveOffset=20`,
        PARAMS,
      ),
    );

    expect(apiClient.prm.personLoad).toHaveBeenCalledWith(
      expect.objectContaining({
        ref_id: "1",
        catch_up_task_retrieve_offset: 10,
        occasion_task_retrieve_offset: 20,
      }),
    );
    expect(data).toMatchObject({
      person: { ref_id: "1" },
      maxCirclesPerPerson: 3,
      location: null,
      accessStatus: null,
    });
  });

  it("is not found for a person who is not there", async () => {
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.prm.personLoad.mockRejectedValue(makeApiError(404));
    apiClient.prm.circleFind.mockResolvedValue({ circles: [] } as never);
    apiClient.prm.personLoadSettings.mockResolvedValue({} as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves one row, changing only its fields, and stays on the person", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "row", row: "name", name: "Ada" },
      calls: "prm.personUpdate",
      with: expect.objectContaining({
        ref_id: "1",
        name: { should_change: true, value: "Ada" },
        circle_ref_ids: { should_change: false },
        catch_up_period: { should_change: false },
      }),
      to: null,
    });
  });

  it("puts the person in its circles", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "row", row: "circles", circleRefIds: "c1,c2" },
      calls: "prm.personUpdate",
      with: expect.objectContaining({
        circle_ref_ids: { should_change: true, value: ["c1", "c2"] },
      }),
      to: null,
    });
  });

  it("catches up on a new period, its window cleared", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "row",
        row: "catch-up",
        catchUpPeriod: RecurringTaskPeriod.WEEKLY,
      },
      calls: "prm.personUpdate",
      with: expect.objectContaining({
        catch_up_period: {
          should_change: true,
          value: RecurringTaskPeriod.WEEKLY,
        },
        catch_up_due_at_day: { should_change: true, value: null },
        catch_up_eisen: { should_change: false },
      }),
      to: null,
    });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.prm.personUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Taken")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("syncs the person's tasks and stays", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "gen" },
      calls: "prm.personRegen",
      with: { ref_id: "1" },
      to: null,
    });
  });

  it("puts the person back as its tasks have it", async () => {
    apiClient.prm.personLoad.mockResolvedValue({
      person: aPerson("1", {
        catch_up_params: { period: RecurringTaskPeriod.WEEKLY } as never,
        sync_pending_since: "2026-06-02T09:00:00Z" as never,
      }),
    } as never);
    apiClient.prm.personUpdate.mockResolvedValue({} as never);

    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "put-back" },
      calls: "prm.personUpdate",
      with: expect.objectContaining({
        ref_id: "1",
        name: { should_change: true, value: "Person 1" },
        circle_ref_ids: { should_change: false },
      }),
      to: null,
    });
  });

  it.each([
    ["archive", "personArchive"],
    ["remove", "personRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `prm.${method}`,
      with: { ref_id: "1" },
      to: PERSONS,
    });
  });

  it("adds a note and stays", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Person:std:1", content: [] },
      to: null,
    });
  });

  it.each(publishPosts(PATH, PARAMS, null))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });
});

describe("the person page, shown", () => {
  const PATTERN = "/app/workspace/apps/prm/persons/:id";
  const PERSON = aPerson("1");
  const BIRTHDAY = anOccasion("8", "20 Jun", {
    name: "Grace's birthday" as OccasionName,
    person_ref_id: "1",
  });

  function show(
    options: { loaded?: object; without?: WorkspaceFeature[] } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        allCircles: [],
        personCircles: [],
        person: PERSON,
        contact: { ref_id: "c1", name: "Grace" },
        occasions: [BIRTHDAY],
        occasionTagsByRefId: {},
        circleRefIds: [],
        maxCirclesPerPerson: 3,
        catchUpTasks: [
          anInboxTask("5", {
            name: "Call Grace" as InboxTaskName,
            owner: `${PERSON_CATCH_UP}:1` as EntityLink,
          }),
        ],
        catchUpTasksTotalCnt: 1,
        catchUpTasksPageSize: 10,
        occasionTasks: [
          anInboxTask("6", {
            name: "Send a card" as InboxTaskName,
            owner: `${PERSON_OCCASION}:8` as EntityLink,
          }),
        ],
        occasionTasksTotalCnt: 1,
        occasionTasksPageSize: 10,
        tags: [],
        location: null,
        note: null,
        publishEntity: null,
        occasionTimeEventBlocks: [
          aFullDaysBlock({ owner: `${PERSON_OCCASION}:8` as EntityLink }),
          aFullDaysBlock({
            ref_id: "99" as EntityId,
            archived: true,
            owner: `${PERSON_OCCASION}:8` as EntityLink,
          }),
        ],
        allTags: [],
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Person:std:1"),
        ...options.loaded,
      },
      action: posts.action,
      routes: [
        {
          path: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          action: posts.action,
        },
      ],
      topLevelInfo:
        options.without === undefined
          ? {}
          : { workspace: aWorkspace(options.without) },
    });
    return { ...rendered, posts };
  }

  it("shows the person, their occasions, tasks and time events", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Grace",
    );
    expect(screen.getByText(/Grace's birthday/u)).toBeTruthy();
    expect(screen.getByText(/Call Grace/u)).toBeTruthy();
    expect(screen.getByText(/Send a card/u)).toBeTruthy();
    expect(screen.getByText("Occasion Time Events")).toBeTruthy();
    expect(
      screen
        .getAllByRole("link", { name: /New/u })
        .map((link) => link.getAttribute("href")),
    ).toContain("/app/workspace/apps/prm/persons/1/occasions/new");
  });

  it.each([
    ["a birthday task", 0, "6"],
    ["a catch up task", 1, "5"],
  ])("marks %s done", async (_, index, refId) => {
    const { user, posts } = show();

    await screen.findByText(/Send a card/u);
    const buttons = screen.getAllByRole("button", { name: "Mark done" });
    await user.click(buttons[index]);

    await expect
      .poll(() => posts.last())
      .toMatchObject({ id: refId, status: InboxTaskStatus.DONE });
  });

  it("saves the name as its row alone, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Grace Murray{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Grace Murray" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("says what a sync would change, once the person has moved on", async () => {
    show({
      loaded: {
        person: aPerson("1", {
          catch_up_params: { period: RecurringTaskPeriod.WEEKLY } as never,
          sync_pending_since: "2026-06-02T09:00:00Z" as never,
          synced: {
            name: "Grace" as never,
            catch_up_params: null,
            synced_time: "2026-06-01T09:00:00Z" as never,
          },
        }),
      },
    });

    expect(await screen.findByText(/Weekly · not synced/u)).toBeTruthy();
    expect(document.querySelector("#person-sync-now")).toBeTruthy();
    expect(screen.getByText("Catch up")).toBeTruthy();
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

  it("changes nothing for someone who may only read them", async () => {
    show({ loaded: { accessStatus: null, note: aNote() } });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Mark done" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Create Note" })).toBeNull();
  });

  it("leaves out the time events when there is no schedule", async () => {
    show({ without: [WorkspaceFeature.SCHEDULE] });

    await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByText("Occasion Time Events")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find person with ID 1!",
    error: "There was an error loading person with ID 1! Please try again!",
  });
});

describe("the person page's revalidation", () => {
  const after = (form: Record<string, string>, formAction = PATH) => {
    const formData = new FormData();
    for (const [key, value] of Object.entries(form)) {
      formData.set(key, value);
    }
    const url = new URL(PATH, "http://localhost");
    return page.shouldRevalidate!({
      currentUrl: url,
      nextUrl: url,
      currentParams: PARAMS,
      nextParams: {},
      formMethod: "POST",
      formAction,
      formData,
      defaultShouldRevalidate: true,
    } as never);
  };

  it("loads it again after a row its tasks copy, for the Sync section", () => {
    expect(after({ intent: "row", row: "catch-up" })).toBe(true);
  });

  it("does not after another row, as the row shows it", () => {
    expect(after({ intent: "row", row: "circles" })).toBe(false);
  });

  it("loads it again after a row of a page under it, which it lists", () => {
    expect(
      after({ intent: "row", row: "name", name: "x" }, PATH + "/occasions/o1"),
    ).toBe(true);
  });
});
