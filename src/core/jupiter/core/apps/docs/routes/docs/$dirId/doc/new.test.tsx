import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import * as page from "#/core/apps/docs/routes/docs/$dirId/doc/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/docs/7/doc/new";

describe("the new doc page", () => {
  it("checks the folder is there and puts the doc in it", async () => {
    apiClient.docs.dirLoad.mockResolvedValue({ dir: { ref_id: "7" } } as never);

    expect(await page.loader(loaderArgs(PATH, { dirId: "7" }))).toEqual({
      parentDirRefId: "7",
      dirId: "7",
    });
  });

  it("is not found for a folder that is not there", async () => {
    apiClient.docs.dirLoad.mockRejectedValue(makeApiError(404));

    await expect(
      page.loader(loaderArgs(PATH, { dirId: "7" })),
    ).rejects.toMatchObject({ status: 404 });
  });
});

describe("the new doc page, shown", () => {
  const PATTERN = "/app/workspace/apps/docs/:dirId/doc/new";

  it("makes the doc in the folder on the first change", async () => {
    const created = vi.fn(() => ({ data: {} }));
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { parentDirRefId: "7", dirId: "7" },
      routes: [
        { path: "/app/workspace/apps/docs/create-action", action: created },
      ],
    });

    await user.type(await screen.findByRole("textbox", { name: "Name" }), "P");

    await expect.poll(() => created.mock.calls.length).toBeGreaterThan(0);
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find the folder for this new doc!",
    error: "There was an error creating the document! Please try again!",
  });
});
