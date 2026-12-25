// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/workspace/core/notes/update";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/notes/update";
const CONTENT = [{ kind: "paragraph", correlation_id: "c1", text: "Hello" }];

function encoded(value: unknown): string {
  return Buffer.from(JSON.stringify(value), "utf-8").toString("base64");
}

describe("saving a note", () => {
  it("saves the content the form sends, base64 encoded", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { id: "n", content: encoded(CONTENT) },
        calls: "notes.noteUpdate",
        with: { ref_id: "n", content: { should_change: true, value: CONTENT } },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("keeps text in other scripts whole", async () => {
    const content = [
      { kind: "paragraph", correlation_id: "c1", text: "Ce faci? 👋" },
    ];

    await expectPost(action, {
      path: PATH,
      form: { id: "n", content: encoded(content) },
      calls: "notes.noteUpdate",
      with: { ref_id: "n", content: { should_change: true, value: content } },
      to: null,
    });
  });

  it("refuses content that is not a note", async () => {
    await expect(
      action(
        actionArgs(PATH, { id: "n", content: encoded([{ kind: "poem" }]) }),
      ),
    ).rejects.toMatchObject({ status: 400 });
    expect(apiClient.notes.noteUpdate).not.toHaveBeenCalled();
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.notes.noteUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("content", "Too long")),
    );

    expect(
      await action(actionArgs(PATH, { id: "n", content: encoded(CONTENT) })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
