// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action, loader } from "#/core/apps/prm/routes/prm/persons/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/persons/new";

describe("the new person page", () => {
  it("loads the circles and how many a person may be in", async () => {
    apiClient.prm.circleFind.mockResolvedValue({
      circles: [{ ref_id: "c1" }],
    } as never);
    apiClient.prm.personLoadSettings.mockResolvedValue({
      max_circles_per_person: 3,
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      allCircles: [{ ref_id: "c1" }],
      maxCirclesPerPerson: 3,
    });
  });

  it("adds a person to catch up with every month", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        name: "Ada",
        circleRefIds: "c1,c2",
        catchUpPeriod: RecurringTaskPeriod.MONTHLY,
        catchUpEisen: Eisen.IMPORTANT,
        catchUpDifficulty: Difficulty.EASY,
        catchUpActionableFromDay: "1",
        catchUpDueAtDay: "",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "prm.personCreate",
      with: {
        name: "Ada",
        circle_ref_ids: ["c1", "c2"],
        catch_up_period: RecurringTaskPeriod.MONTHLY,
        catch_up_eisen: Eisen.IMPORTANT,
        catch_up_difficulty: Difficulty.EASY,
        catch_up_actionable_from_day: 1,
        catch_up_actionable_from_month: undefined,
        catch_up_due_at_day: undefined,
        catch_up_due_at_month: undefined,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      returns: { new_person: { ref_id: "1" } },
      to: "/app/workspace/apps/prm/persons/1",
    });
  });

  it("adds a person with no catching up, and nothing to schedule", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        name: "Ada",
        circleRefIds: "",
        catchUpPeriod: "none",
        catchUpEisen: Eisen.IMPORTANT,
        schedulability: Schedulability.SCHEDULABLE,
      },
      calls: "prm.personCreate",
      with: expect.objectContaining({
        circle_ref_ids: [],
        catch_up_period: undefined,
        catch_up_eisen: undefined,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      }),
      returns: { new_person: { ref_id: "1" } },
      to: "/app/workspace/apps/prm/persons/1",
    });
  });

  it("comes back to add another", async () => {
    apiClient.prm.personCreate.mockResolvedValue({
      new_person: { ref_id: "1" },
    } as never);

    const result = await action(
      actionArgs(PATH, {
        intent: CREATE_AND_ANOTHER_INTENT,
        name: "Ada",
        catchUpPeriod: "none",
      }),
    );

    expect(locationOf(result)).toMatch(/persons\/new\?/u);
  });
});
