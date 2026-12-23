// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
} from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/core/notes/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/notes/n";
const PARAMS = { id: "n" };

describe("the note page", () => {
  it("loads the note and what it hangs off", async () => {
    apiClient.notes.noteLoad.mockResolvedValue({
      note: { ref_id: "n" },
      owner: { ref_id: "7" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      note: { ref_id: "n" },
      owner: { ref_id: "7" },
    });
    expect(apiClient.notes.noteLoad).toHaveBeenCalledWith({
      ref_id: "n",
      allow_archived: true,
    });
  });

  it("is not found for a note that is not there", async () => {
    apiClient.notes.noteLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the notes",
    async (intent, verb) => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `notes.note${verb}`,
        with: { ref_id: "n" },
        to: "/app/workspace/core/notes",
      });
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.notes.noteArchive.mockRejectedValue(
      makeApiError(409, validationErrorBody("body", "Already archived")),
    );

    expect(
      await action(actionArgs(PATH, { intent: "archive" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
