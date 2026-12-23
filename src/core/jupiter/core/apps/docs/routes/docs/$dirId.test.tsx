// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { AccessLevel } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost, publishPosts } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/docs/routes/docs/$dirId";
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

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      parentAccessDenied: false,
      showSharedWithMe: true,
      sharedDirs: [{ ref_id: "d" }],
      sharedDocs: [{ ref_id: "s" }],
    });
  });

  it("lists nothing shared in another folder", async () => {
    withFolder("1", AccessLevel.OWNER);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      showSharedWithMe: false,
      sharedDirs: [],
    });
    expect(apiClient.docs.docsFindShared).not.toHaveBeenCalled();
  });

  it("lists nothing shared in a root folder shared with the user", async () => {
    withFolder(null, AccessLevel.READER);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      showSharedWithMe: false,
    });
  });

  it("opens the doc the list shows first, the last changed by default", async () => {
    withFolder("1", AccessLevel.OWNER);

    await loader(loaderArgs(PATH, PARAMS));
    await loader(loaderArgs(`${PATH}?docs%5Bsort%5D=name_asc`, PARAMS));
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

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      parentAccessDenied: true,
      dirLoad: null,
      showSharedWithMe: false,
    });
  });

  it("is not found for a folder that is not there", async () => {
    apiClient.docs.dirLoad.mockRejectedValue(makeApiError(404));
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the folder page's action", () => {
  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
