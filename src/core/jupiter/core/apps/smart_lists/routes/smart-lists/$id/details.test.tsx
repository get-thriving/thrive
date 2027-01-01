import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AccessLevel } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import { aSmartList } from "#/core/apps/smart_lists/testing/smart-list";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import {
  aPlaysEntry,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
import * as page from "#/core/apps/smart_lists/routes/smart-lists/$id/details";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/smart-lists/1/details";
const PARAMS = { id: "1" };
const LIST = "/app/workspace/apps/smart-lists/1";

describe("the smart list details", () => {
  it("loads the list, its note and its tags", async () => {
    withSummaries();
    apiClient.initiatives.initiativeMeasureFindForSubject.mockResolvedValue({
      entries: [{ initiative: { ref_id: "4" } }],
    } as never);
    apiClient.smartLists.smartListLoad.mockResolvedValue({
      smart_list: { ref_id: "1" },
      note: null,
      tags: [],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      smartList: { ref_id: "1" },
      tags: [],
      allTags: [],
      accessStatus: null,
      initiatives: [{ initiative: { ref_id: "4" } }],
    });
    expect(
      apiClient.initiatives.initiativeMeasureFindForSubject,
    ).toHaveBeenCalledWith({ subject: "SmartList:std:1" });
  });

  it.each([
    [
      { row: "name", name: "Books" },
      {
        name: { should_change: true, value: "Books" },
        icon: { should_change: false },
      },
    ],
    [
      { row: "icon", icon: "📚" },
      {
        name: { should_change: false },
        icon: { should_change: true, value: "📚" },
      },
    ],
    [
      { row: "icon", icon: "" },
      {
        name: { should_change: false },
        icon: { should_change: true, value: undefined },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.smartLists.smartListUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.smartLists.smartListUpdate).toHaveBeenCalledWith({
      ref_id: "1",
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.smartLists.smartListUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("adds a note to the list", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "SmartList:std:1", content: [] },
      to: PATH,
    });
  });

  it("archives the list and stays on it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "smartLists.smartListArchive",
      with: { ref_id: "1" },
      to: LIST,
    });
  });

  it("removes the list and goes back to the lists", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "smartLists.smartListRemove",
      with: { ref_id: "1" },
      to: "/app/workspace/apps/smart-lists",
    });
  });
});

describe("the smart list details, shown", () => {
  const PATTERN = "/app/workspace/apps/smart-lists/:id/details";

  function show(accessStatus = anAccessStatus("SmartList:1")) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        smartList: aSmartList("1"),
        initiatives: [
          {
            initiative: anInitiative("1", "Year of health"),
            measure: aPlaysEntry(),
          },
        ],
        note: null,
        tags: [],
        allTags: [],
        owner: { ref_id: "1", name: "Ada" },
        accessStatus,
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("saves the smart list's name as a row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Novels{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Novels" });
  });

  it("adds a note when there is none", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-note" });
  });

  it("changes nothing for a reader", async () => {
    show(anAccessStatus("SmartList:1", AccessLevel.READER));

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  it("says which initiatives it is in, and can go in another", async () => {
    show();

    const row = await screen.findByRole("link", { name: /Year of health/u });
    expect(row).toHaveAttribute("href", "/app/workspace/apps/initiatives/1");
    expect(row).toHaveTextContent("On track");
    expect(
      screen
        .getByRole("link", { name: "Add To Initiative" })
        .getAttribute("href"),
    ).toMatch("/app/workspace/apps/initiatives/add?subject=");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find smart list details for #1!",
    error:
      "There was an error loading smart list details for #1! Please try again!",
  });
});
