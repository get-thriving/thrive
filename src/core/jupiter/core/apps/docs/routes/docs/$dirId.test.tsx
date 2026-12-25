import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { UserLight } from "@jupiter/webapi-client";
import { AccessLevel } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { expectPost, publishPosts } from "#/core/testing/route-cases";
import {
  aDir,
  aDirLoad,
  aDocEntry as aFolderDoc,
  aSubdirEntry,
} from "#/core/apps/docs/testing/dir";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/docs/routes/docs/$dirId";
import { USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON } from "#/core/infra/errors";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

vi.mock("#/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/apps/docs/7";
const PARAMS = { dirId: "7" };

function aDocEntry(refId: string, name: string, modified: string) {
  return {
    doc: {
      ref_id: refId,
      name,
      created_time: "2026-01-01T00:00:00Z",
      last_modified_time: modified,
    },
  };
}

function withFolder(parent: string | null, accessLevel: AccessLevel) {
  apiClient.docs.dirLoad.mockResolvedValue({
    dir: { ref_id: "7", parent_dir_ref_id: parent },
    entries: [
      aDocEntry("10", "Beta", "2026-06-05T00:00:00Z"),
      aDocEntry("11", "Alpha", "2026-06-01T00:00:00Z"),
    ],
    subdirs: [],
    access_status: { access_level: accessLevel },
  } as never);
  apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
}

describe("the folder page's loader", () => {
  it("lists what is shared with the user in their own root folder", async () => {
    withFolder(null, AccessLevel.OWNER);
    apiClient.docs.docsFindShared.mockResolvedValue({
      dirs: [{ ref_id: "d" }],
      docs: [{ ref_id: "s" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      parentAccessDenied: false,
      showSharedWithMe: true,
      sharedDirs: [{ ref_id: "d" }],
      sharedDocs: [{ ref_id: "s" }],
    });
  });

  it("lists nothing shared in another folder", async () => {
    withFolder("1", AccessLevel.OWNER);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      showSharedWithMe: false,
      sharedDirs: [],
    });
    expect(apiClient.docs.docsFindShared).not.toHaveBeenCalled();
  });

  it("lists nothing shared in a root folder shared with the user", async () => {
    withFolder(null, AccessLevel.READER);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      showSharedWithMe: false,
    });
  });

  it("opens the doc the list shows first, the last changed by default", async () => {
    withFolder("1", AccessLevel.OWNER);

    await page.loader(loaderArgs(PATH, PARAMS));
    await page.loader(loaderArgs(`${PATH}?docs%5Bsort%5D=name_asc`, PARAMS));
    const [first, second] = vi
      .mocked(openDefaultBranch)
      .mock.calls.map((call) => call[3]("2026-06-15" as never, "ada"));

    expect(first).toBe(`${PATH}/doc/10`);
    expect(second).toBe(`${PATH}/doc/11`);
  });

  it("still shows a doc shared out of a folder the user may not see", async () => {
    apiClient.docs.dirLoad.mockRejectedValue(
      makeApiError(401, { reason: USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON }),
    );
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      parentAccessDenied: true,
      dirLoad: null,
      showSharedWithMe: false,
    });
  });

  it("is not found for a folder that is not there", async () => {
    apiClient.docs.dirLoad.mockRejectedValue(makeApiError(404));
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the folder page's action", () => {
  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });
});

describe("the folder page, shown", () => {
  const PATTERN = "/app/workspace/apps/docs/:dirId";
  const ROOT = aDir("1", "Root", null);
  const WORK = aDir("7", "Work", "1");
  const TAG = aTag("t", "Urgent");
  const GRACE = { ref_id: "2", name: "Grace" } as UserLight;

  const PLANS = aFolderDoc(
    "10",
    "Plans",
    { created: "2026-06-01T09:00:00Z", modified: "2026-06-10T09:00:00Z" },
    [TAG],
    "The plan is simple",
  );
  const NOTES = aFolderDoc("11", "Notes", {
    created: "2026-06-05T09:00:00Z",
    modified: "2026-06-02T09:00:00Z",
  });

  function show(
    options: {
      path?: string;
      phone?: boolean;
      loaded?: object;
      dirLoad?: object | null;
    } = {},
  ) {
    return renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATTERN,
      phone: options.phone,
      loaderData: {
        dirId: "7",
        parentAccessDenied: false,
        dirLoad:
          options.dirLoad === undefined
            ? {
                ...aDirLoad(
                  WORK,
                  [aSubdirEntry(aDir("8", "Archive", "7"), [TAG])],
                  [PLANS, NOTES],
                ),
                parent_dir: ROOT,
                parent_dir_access_status: anAccessStatus("Dir:std:1"),
              }
            : options.dirLoad,
        allTags: [TAG],
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Dir:std:7"),
        showSharedWithMe: false,
        sharedDirs: [],
        sharedDocs: [],
        ...options.loaded,
      },
      children: [
        { path: "doc/:docId", Component: () => <p>The doc opened</p> },
      ],
    });
  }

  it("lists the folder's folders and docs, and opens the last changed", async () => {
    show();

    expect(await screen.findByText("The doc opened")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Archive/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/docs/8");
    expect(
      screen.getByRole("link", { name: /Plans/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/docs/7/doc/10");
    expect(screen.getByText("The plan is simple")).toBeTruthy();
    expect(screen.getByRole("link", { name: ".." }).getAttribute("href")).toBe(
      "/app/workspace/apps/docs/1",
    );
    expect(screen.queryByRole("link", { name: /My docs/u })).toBeNull();
  });

  it.each([
    ["name_asc", ["Notes", "Plans"]],
    ["name_desc", ["Plans", "Notes"]],
    ["created_asc", ["Plans", "Notes"]],
    ["created_desc", ["Notes", "Plans"]],
    ["modified_asc", ["Notes", "Plans"]],
    ["modified_desc", ["Plans", "Notes"]],
  ])("sorts the docs by %s", async (sort, order) => {
    show({ phone: true, path: `${PATH}?docs[sort]=${sort}` });

    const docs = await screen.findAllByRole("link", { name: /Plans|Notes/u });
    expect(
      docs.map((link) => link.textContent?.match(/Plans|Notes/u)?.[0]),
    ).toEqual(order);
  });

  it("shows only what has the tags picked", async () => {
    show({ phone: true, path: `${PATH}?docs[tags]=t` });

    expect(await screen.findByRole("link", { name: /Plans/u })).toBeTruthy();
    expect(screen.getByRole("link", { name: /Archive/u })).toBeTruthy();
    expect(screen.queryByRole("link", { name: /Notes/u })).toBeNull();
  });

  it("lists what is shared with the user, and leads back to their own", async () => {
    show({
      phone: true,
      loaded: {
        showSharedWithMe: true,
        accessStatus: anAccessStatus("Dir:std:7", AccessLevel.READER),
        sharedDirs: [
          { dir: aDir("20", "Their folder", "19"), tags: [], owner: GRACE },
        ],
        sharedDocs: [
          {
            ...aFolderDoc("21", "Their doc", {
              created: "2026-06-01T09:00:00Z",
              modified: "2026-06-01T09:00:00Z",
            }),
            owner: GRACE,
          },
        ],
      },
    });

    expect(await screen.findByText("Shared with me")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Their folder/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/docs/20");
    expect(
      screen.getByRole("link", { name: /Their doc/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/docs/2/doc/21");
    expect(
      screen.getByRole("link", { name: /My docs/u }).getAttribute("href"),
    ).toBe("/app/workspace/apps/docs/root-redirect");
  });

  it("says to make something in an empty root folder", async () => {
    show({ dirLoad: aDirLoad(ROOT, [], []) });

    expect(
      await screen.findByText(
        "There are no folders or docs to show here. Use the + button for a new doc or New Folder in the actions bar.",
      ),
    ).toBeTruthy();
  });

  it("says the user may not see a folder kept from them", async () => {
    show({ loaded: { parentAccessDenied: true }, dirLoad: null });

    expect(await screen.findByText("Access Denied")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "My docs" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/docs/root-redirect");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    error: "There was an error loading the docs! Please try again!",
  });
});
