import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { aNote } from "#/core/common/sub/notes/testing/note";
import * as page from "#/core/apps/working_mem/routes/working-mem";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { PUBLISH_INTENTS, locationOf } from "#/core/testing/route-cases";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/working-mem";

describe("the working mem page", () => {
  it("loads the current working mem", async () => {
    const entry = { working_mem: { ref_id: "1" }, note: { ref_id: "2" } };
    apiClient.workingMem.workingMemLoadCurrent.mockResolvedValue({
      entry,
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({ entry });
  });

  it.each(PUBLISH_INTENTS)(
    "does %s and comes back to the page",
    async (intent, form, method, args) => {
      apiClient.publish[method].mockResolvedValue({} as never);

      const result = await page.action(actionArgs(PATH, { intent, ...form }));

      expect(apiClient.publish[method]).toHaveBeenCalledWith(args);
      expect(locationOf(result)).toBe(PATH);
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.publish.publishEntityActivate.mockRejectedValue(
      makeApiError(422, validationErrorBody(null, "Not yet")),
    );

    expect(
      await page.action(
        actionArgs(PATH, {
          intent: "activate-publish",
          publishEntityRefId: "3",
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the working mem page, shown", () => {
  it("shows the note of the working mem, with a way to its settings", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: {
        entry: {
          working_mem: { ref_id: "1" },
          note: aNote(),
          publish_entity: null,
        },
      },
    });

    expect(await screen.findByText("Working Mem")).toBeTruthy();
    expect(
      screen
        .getByRole("link", { name: "Settings" })
        .getAttribute("href")
        ?.split("?")[0],
    ).toBe("/app/workspace/apps/working-mem/settings");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the working mem! Please try again!",
  });
});
