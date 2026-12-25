// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { action } from "#/core/apps/docs/routes/docs/create-action";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const CONTENT = [{ kind: "paragraph", correlation_id: "c-1", text: "Hello" }];

function form(overrides: Record<string, string> = {}) {
  return {
    idempotencyKey: "key-1",
    name: "Plans",
    parentDirRefId: "7",
    content: Buffer.from(JSON.stringify(CONTENT)).toString("base64"),
    ...overrides,
  };
}

describe("the action that creates a doc", () => {
  it("creates the doc from the form and gives back the doc and its note", async () => {
    apiClient.docs.docCreate.mockResolvedValue({
      new_doc: { ref_id: "10" },
      new_note: { ref_id: "11" },
    } as never);

    const result = await action(actionArgs("/app/workspace/docs", form()));

    expect(apiClient.docs.docCreate).toHaveBeenCalledWith({
      idempotency_key: "key-1",
      name: "Plans",
      content: CONTENT,
      parent_dir_ref_id: "7",
    });
    expect(result).toEqual({
      theType: "no-error-some-data",
      data: { new_doc: { ref_id: "10" }, new_note: { ref_id: "11" } },
    });
  });

  it("shows what the WebAPI refused on the form", async () => {
    apiClient.docs.docCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Name is too long")),
    );

    const result = await action(actionArgs("/app/workspace/docs", form()));

    expect(result).toMatchObject({ theType: "some-error-no-data" });
  });

  it("fails the page when the WebAPI fails", async () => {
    apiClient.docs.docCreate.mockRejectedValue(makeApiError(500));

    await expect(
      action(actionArgs("/app/workspace/docs", form())),
    ).rejects.toMatchObject({ status: 500 });
  });
});
