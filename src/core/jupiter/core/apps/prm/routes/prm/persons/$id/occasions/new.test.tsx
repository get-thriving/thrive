// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { OccasionKind, Schedulability } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action } from "#/core/apps/prm/routes/prm/persons/$id/occasions/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/persons/1/occasions/new";
const PARAMS = { id: "1" };
const FORM = {
  name: "Birthday",
  kind: OccasionKind.BIRTHDAY,
  date: "1990-06-15",
  schedulability: Schedulability.NOT_SCHEDULABLE,
};

describe("the new occasion page", () => {
  it("adds the occasion to the person and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: FORM,
      calls: "prm.occasionCreate",
      with: {
        person_ref_id: "1",
        name: "Birthday",
        kind: OccasionKind.BIRTHDAY,
        date: "1990-06-15",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      returns: { new_occasion: { ref_id: "o1" } },
      to: "/app/workspace/apps/prm/persons/1/occasions/o1",
    });
  });

  it("comes back to add another", async () => {
    apiClient.prm.occasionCreate.mockResolvedValue({
      new_occasion: { ref_id: "o1" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }, PARAMS),
    );

    expect(locationOf(result)).toMatch(/occasions\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.prm.occasionCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("date", "Not a date")),
    );

    expect(await action(actionArgs(PATH, FORM, PARAMS))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
