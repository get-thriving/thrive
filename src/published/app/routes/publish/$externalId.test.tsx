import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";

import * as page from "~/routes/publish/$externalId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

function sharedIs(owner: string) {
  apiClient.publish.publishEntityLoadByExternalId.mockResolvedValue({
    publish_entity: { owner },
  } as never);
}

function load(path = "/publish/ext") {
  return loader(loaderArgs(path, { externalId: "ext" }));
}

describe("the link to anything published", () => {
  it.each([
    ["TodoTask:std:1", "/todo-task/ext"],
    ["Vacation:std:1", "/vacation/ext"],
    ["Journal:std:1", "/journal/ext"],
    ["TimePlan:std:1", "/time-plan/ext"],
    ["ScheduleEventInDay:std:1", "/schedule-event-in-day/ext"],
    ["ScheduleEventFullDays:std:1", "/schedule-event-full-days/ext"],
    ["SmartList:std:1", "/smart-list/ext"],
    ["SmartListItem:std:1", "/smart-list/item/ext"],
    ["Metric:std:1", "/metric/ext"],
    ["MetricEntry:std:1", "/metric/entry/ext"],
    ["Doc:std:1", "/doc/doc/ext"],
    ["Dir:std:1", "/doc/dir/ext"],
    ["Person:std:1", "/person/ext"],
    ["Habit:std:1", "/habit/ext"],
    ["HabitStack:std:1", "/habit-stack/ext"],
    ["Chore:std:1", "/chore/ext"],
    ["ChoreStack:std:1", "/chore-stack/ext"],
    ["BigPlan:std:1", "/big-plan/ext"],
    ["ScheduleStream:std:1", "/schedule-stream/ext"],
  ])("opens the page of a %s", async (owner, location) => {
    sharedIs(owner);

    const response = await load();

    expect(response?.headers.get("Location")).toBe(location);
  });

  it("keeps the query, so a link to a day of a calendar still opens on it", async () => {
    sharedIs("ScheduleStream:std:1");

    const response = await load("/publish/ext?date=2026-06-15&period=daily");

    expect(response?.headers.get("Location")).toBe(
      "/schedule-stream/ext?date=2026-06-15&period=daily",
    );
  });

  it("is not found for a kind of thing that has no published page", async () => {
    sharedIs("Vision:std:1");

    await expect(load()).rejects.toMatchObject({ status: 404 });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.publish.publishEntityLoadByExternalId.mockRejectedValue(
      makeApiError(404),
    );

    await expect(load()).rejects.toMatchObject({ status: 404 });
  });
});

describe("the redirect to a published entity, when it cannot go", () => {
  itExplainsLoadErrors(page, {
    path: "/publish/ext",
    pattern: "/publish/:externalId",
    notFound: "Could not find published entity ext!",
    error: "There was an error loading published entity ext! Please try again!",
  });
});
