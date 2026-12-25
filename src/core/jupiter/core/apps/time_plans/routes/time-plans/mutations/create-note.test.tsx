// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/create-note";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/create-note";

describe("adding a note from a time plan", () => {
  it("adds a note to the entity named", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { ownerTag: NamedEntityTag.CHORE, ownerRefId: "4" },
        calls: "notes.noteCreate",
        with: { owner: "Chore:std:4", content: [] },
        returns: { new_note: { ref_id: "n" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { new_note: { ref_id: "n" } },
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.notes.noteCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(PATH, { ownerTag: NamedEntityTag.CHORE, ownerRefId: "4" }),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
