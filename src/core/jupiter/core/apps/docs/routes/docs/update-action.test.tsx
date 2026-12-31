// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { action } from "#/core/apps/docs/routes/docs/update-action";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/docs/update-action";
const CONTENT = [{ kind: "paragraph", correlation_id: "c-1", text: "Hello" }];

function form() {
  return {
    docId: "10",
    noteId: "11",
    name: "Plans",
    content: Buffer.from(JSON.stringify(CONTENT)).toString("base64"),
  };
}

describe("the action that saves a doc", () => {
  it("renames the doc and saves its note", async () => {
    apiClient.docs.docUpdate.mockResolvedValue({} as never);
    apiClient.notes.noteUpdate.mockResolvedValue({} as never);

    const result = await action(actionArgs(PATH, form()));

    expect(apiClient.docs.docUpdate).toHaveBeenCalledWith({
      ref_id: "10",
      name: { should_change: true, value: "Plans" },
      parent_dir_ref_id: { should_change: false },
    });
    expect(apiClient.notes.noteUpdate).toHaveBeenCalledWith({
      ref_id: "11",
      content: { should_change: true, value: CONTENT },
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.docs.docUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, form()))).toMatchObject({
      theType: "some-error-no-data",
    });
    expect(apiClient.notes.noteUpdate).not.toHaveBeenCalled();
  });
});
