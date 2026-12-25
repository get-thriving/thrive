import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { aSmartList } from "#/core/apps/smart_lists/testing/smart-list";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/smart_lists/routes/smart-lists";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

vi.mock("#/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/apps/smart-lists";

function aList(refId: string, ownerRefId: string) {
  return { smart_list: { ref_id: refId }, owner: { ref_id: ownerRefId } };
}

describe("the smart lists page", () => {
  it("loads the lists and their tags", async () => {
    const entries = [aList("1", "bob")];
    apiClient.smartLists.smartListFind.mockResolvedValue({ entries } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      entries,
      allTags: [],
    });
  });

  it("opens the user's own first list, else the first one", async () => {
    const entries = [aList("1", "bob"), aList("2", "ada")];
    apiClient.smartLists.smartListFind.mockResolvedValue({ entries } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await page.loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBe(`${PATH}/2`);
    expect(pick("2026-06-15" as never, "carol")).toBe(`${PATH}/1`);
  });

  it("opens nothing when there are no lists", async () => {
    apiClient.smartLists.smartListFind.mockResolvedValue({
      entries: [],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await page.loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBeUndefined();
  });
});

describe("the smart lists page, shown", () => {
  const ADA = { ref_id: "1", name: "Ada" };
  const BOOKS = {
    smart_list: aSmartList("s1"),
    tags: [aTag("t1", "Reading")],
    owner: ADA,
  };
  const FILMS = {
    smart_list: aSmartList("s2", { name: "Films" as never }),
    tags: [],
    owner: ADA,
  };

  function show(path = PATH, entries: object[] = [BOOKS, FILMS]) {
    return renderRoute(page, {
      path,
      pattern: PATH,
      loaderData: { entries, allTags: [aTag("t1", "Reading")] },
      children: [{ path: ":id", Component: () => null }],
    });
  }

  it("lists the smart lists with their tags", async () => {
    show();

    const books = await screen.findByRole("link", { name: /Books/u });
    expect(books.getAttribute("href")?.split("?")[0]).toBe(
      "/app/workspace/apps/smart-lists/s1",
    );
    expect(books).toHaveTextContent("Reading");
    expect(screen.getByRole("link", { name: /Films/u })).toBeTruthy();
  });

  it("keeps the smart lists with a tag picked", async () => {
    show(`${PATH}?smart-lists[tags]=t1`);

    expect(await screen.findByRole("link", { name: /Books/u })).toBeTruthy();
    expect(screen.queryByRole("link", { name: /Films/u })).toBeNull();
  });

  it("says to make one when there are none", async () => {
    show(PATH, []);

    expect(
      await screen.findByText(
        "There are no smart lists to show. You can create a new smart list.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the smart lists! Please try again!",
  });
});
