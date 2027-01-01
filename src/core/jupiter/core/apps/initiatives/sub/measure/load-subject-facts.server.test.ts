import { NamedEntityTag } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import { loadSubjectFacts } from "#/core/apps/initiatives/sub/measure/load-subject-facts.server";
import {
  aCheckEntry,
  aGymEntry,
  aMealsEntry,
  aPlaysEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";
import { aSmartListItem } from "#/core/apps/smart_lists/testing/smart-list-item";
import { apiClient } from "#/core/testing/fake-api-client";

const load = (tag: Parameters<typeof loadSubjectFacts>[1]["tag"]) =>
  loadSubjectFacts(apiClient as never, { tag, refId: "7" }, "2026-01-01");
const ARGS = { ref_id: "7", allow_archived: false };

it("loads a metric, with what it starts from", async () => {
  apiClient.metrics.metricLoad.mockResolvedValue({
    metric: aWeightEntry().metric,
    metric_entries: [
      aMetricEntry("1", { value: 95, collection_time: "2025-12-30" }),
    ],
  } as never);

  expect(await load(NamedEntityTag.METRIC)).toMatchObject({
    name: "Weight",
    startValue: 95,
  });
  expect(apiClient.metrics.metricLoad).toHaveBeenCalledWith(ARGS);
});

it("loads a list, with what is done of it", async () => {
  apiClient.smartLists.smartListLoad.mockResolvedValue({
    smart_list: aPlaysEntry().smart_list,
    smart_list_items: [aSmartListItem("1", { is_done: true })],
  } as never);

  expect(await load(NamedEntityTag.SMART_LIST)).toMatchObject({
    name: "Famous plays",
    done: 1,
    all: 1,
  });
  expect(apiClient.smartLists.smartListLoad).toHaveBeenCalledWith(ARGS);
});

it("loads a big plan, a habit or a chore", async () => {
  apiClient.bigPlans.bigPlanLoad.mockResolvedValue({
    big_plan: aCheckEntry().big_plan,
  } as never);
  apiClient.habits.habitLoad.mockResolvedValue({
    habit: aGymEntry().habit,
  } as never);
  apiClient.chores.choreLoad.mockResolvedValue({
    chore: aMealsEntry().chore,
  } as never);

  expect((await load(NamedEntityTag.BIG_PLAN)).name).toBe("Medical check");
  expect((await load(NamedEntityTag.HABIT)).name).toBe("Go to the gym");
  expect((await load(NamedEntityTag.CHORE)).name).toBe("Plan the meals");
  expect(apiClient.bigPlans.bigPlanLoad).toHaveBeenCalledWith(ARGS);
  expect(apiClient.habits.habitLoad).toHaveBeenCalledWith(ARGS);
  expect(apiClient.chores.choreLoad).toHaveBeenCalledWith(ARGS);
});
