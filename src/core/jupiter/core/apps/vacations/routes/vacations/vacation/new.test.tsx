// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { locationOf } from "#/core/testing/route-cases";
import { action } from "#/core/apps/vacations/routes/vacations/vacation/new";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/vacations/vacation/new";
const FORM = { name: "Lisbon", startDate: "2026-07-01", endDate: "2026-07-08" };

describe("the new vacation page", () => {
  it("makes the vacation and opens it", async () => {
    apiClient.vacations.vacationCreate.mockResolvedValue({
      new_vacation: { ref_id: "5" },
    } as never);

    const result = await action(actionArgs(PATH, FORM));

    expect(apiClient.vacations.vacationCreate).toHaveBeenCalledWith({
      name: "Lisbon",
      start_date: "2026-07-01",
      end_date: "2026-07-08",
    });
    expect(locationOf(result)).toBe("/app/workspace/apps/vacations/vacation/5");
  });

  it("comes back to make another", async () => {
    apiClient.vacations.vacationCreate.mockResolvedValue({
      new_vacation: { ref_id: "5" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/vacation\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.vacations.vacationCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("end_date", "Before the start")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
