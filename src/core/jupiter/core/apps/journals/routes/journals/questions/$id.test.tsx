// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/journals/routes/journals/questions/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/questions/q1";
const PARAMS = { id: "q1" };

describe("the journal question page", () => {
  it("loads the question", async () => {
    apiClient.journals.journalQuestionLoad.mockResolvedValue({
      journal_question: { ref_id: "q1" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      journalQuestion: { ref_id: "q1" },
    });
  });

  it("is not found for a question that is not there", async () => {
    apiClient.journals.journalQuestionLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the question", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "What went badly?" },
      calls: "journals.journalQuestionUpdate",
      with: {
        ref_id: "q1",
        name: { should_change: true, value: "What went badly?" },
      },
      to: PATH,
    });
  });

  it.each([
    [
      "archive",
      "journalQuestionArchive",
      "/app/workspace/apps/journals/questions",
    ],
    [
      "remove",
      "journalQuestionRemove",
      "/app/workspace/apps/journals/questions",
    ],
  ])("does %s", async (intent, method, to) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `journals.${method}`,
      with: { ref_id: "q1" },
      to,
    });
  });
});
