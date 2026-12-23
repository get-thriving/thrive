// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod, Schedulability } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost, publishPosts } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/prm/routes/prm/persons/$id";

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

    const data = await loader(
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

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the person and how often to catch up", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "Ada",
        circleRefIds: "c1",
        catchUpPeriod: RecurringTaskPeriod.WEEKLY,
        catchUpDueAtDay: "3",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "prm.personUpdate",
      with: expect.objectContaining({
        ref_id: "1",
        name: { should_change: true, value: "Ada" },
        circle_ref_ids: { should_change: true, value: ["c1"] },
        catch_up_period: {
          should_change: true,
          value: RecurringTaskPeriod.WEEKLY,
        },
        catch_up_due_at_day: { should_change: true, value: 3 },
        catch_up_due_at_month: { should_change: true, value: undefined },
      }),
      to: PERSONS,
    });
  });

  it("stops catching up, with nothing to schedule", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "Ada",
        circleRefIds: "",
        catchUpPeriod: "none",
        catchUpDueAtDay: "3",
      },
      calls: "prm.personUpdate",
      with: expect.objectContaining({
        catch_up_period: { should_change: true, value: undefined },
        catch_up_due_at_day: { should_change: true, value: undefined },
        schedulability: {
          should_change: true,
          value: Schedulability.NOT_SCHEDULABLE,
        },
      }),
      to: PERSONS,
    });
  });

  it.each([
    ["regen", "personRegen", PATH],
    ["archive", "personArchive", PERSONS],
    ["remove", "personRemove", PERSONS],
  ])("does %s", async (intent, method, to) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `prm.${method}`,
      with: { ref_id: "1" },
      to,
    });
  });

  it("adds a note", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Person:std:1", content: [] },
      to: PATH,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
