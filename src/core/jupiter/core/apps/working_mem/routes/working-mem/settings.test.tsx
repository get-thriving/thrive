// @vitest-environment node
import { RecurringTaskPeriod, Schedulability } from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";

import {
  action,
  loader,
} from "#/core/apps/working_mem/routes/working-mem/settings";
import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { locationOf } from "#/core/testing/route-cases";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/working-mem/settings";

describe("the working mem settings", () => {
  it("loads how often the working mem is cleaned up", async () => {
    apiClient.workingMem.workingMemLoadSettings.mockResolvedValue({
      generation_period: RecurringTaskPeriod.WEEKLY,
      cleanup_task_scheduling_params: { schedulability: "x" },
      clean_up_inbox_tasks: [],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      generationPeriod: RecurringTaskPeriod.WEEKLY,
      cleanupTaskSchedulingParams: { schedulability: "x" },
      cleanUpInboxTasks: [],
    });
  });

  it("saves the period and the scheduling of the clean up", async () => {
    apiClient.workingMem.workingMemUpdateSettings.mockResolvedValue(
      {} as never,
    );

    const result = await action(
      actionArgs(PATH, {
        intent: "update",
        generationPeriod: RecurringTaskPeriod.DAILY,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      }),
    );

    expect(apiClient.workingMem.workingMemUpdateSettings).toHaveBeenCalledWith(
      expect.objectContaining({
        generation_period: {
          should_change: true,
          value: RecurringTaskPeriod.DAILY,
        },
        schedulability: {
          should_change: true,
          value: Schedulability.NOT_SCHEDULABLE,
        },
      }),
    );
    expect(locationOf(result)).toBe(PATH);
  });

  it("fails the page when the WebAPI fails", async () => {
    apiClient.workingMem.workingMemUpdateSettings.mockRejectedValue(
      makeApiError(500),
    );

    await expect(
      action(
        actionArgs(PATH, {
          intent: "update",
          generationPeriod: RecurringTaskPeriod.DAILY,
        }),
      ),
    ).rejects.toMatchObject({ status: 500 });
  });
});
