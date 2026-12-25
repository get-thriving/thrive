import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { aDir, aDirLoad, aDocEntry } from "@jupiter/core/apps/docs/testing/dir";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/doc/dirtree/$externalId/$dirId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const work = { ref_id: "t1", name: "work" };
const home = { ref_id: "t2", name: "home" };

function sharing(dir: { ref_id: string; parent_dir_ref_id?: string }) {
  apiClient.docs.dirLoadPublicFromDir.mockResolvedValue({
    dir: { name: "Notes", last_modified_time: "2026-06-15T09:00:00Z", ...dir },
    subdirs: [{ tags: [work] }],
    entries: [{ tags: [work, home] }, { tags: [] }],
  } as never);
  apiClient.publish.publishEntityLoadByExternalId.mockResolvedValue({
    publish_entity: { owner: "Dir:std:root" },
  } as never);
}

function load(dirId: string) {
  return loader(
    loaderArgs(`/publish/doc/dirtree/ext/${dirId}`, {
      externalId: "ext",
      dirId,
    }),
  );
}

describe("the published folder", () => {
  it("lists a folder below the one shared, and the tags of what is in it", async () => {
    sharing({ ref_id: "d", parent_dir_ref_id: "root" });

    const result = await load("d");

    expect(apiClient.docs.dirLoadPublicFromDir).toHaveBeenCalledWith({
      external_id: "ext",
      ref_id: "d",
    });
    expect(result).toMatchObject({
      externalId: "ext",
      publishedRootDirRefId: "root",
      allTags: [work, home],
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Notes",
      summary: "1 folder(s), 2 doc(s)",
      ogType: "website",
    });
  });

  it("has no way back from the folder that was shared", async () => {
    sharing({ ref_id: "root" });

    expect((await load("root"))?.returnLocation).toBeUndefined();
  });

  it("goes back to the folder that was shared from one right below it", async () => {
    sharing({ ref_id: "d", parent_dir_ref_id: "root" });

    expect((await load("d"))?.returnLocation).toBe("/doc/dirtree/ext/root");
  });

  it("goes back to the parent from one further down", async () => {
    sharing({ ref_id: "d2", parent_dir_ref_id: "d" });

    expect((await load("d2"))?.returnLocation).toBe("/doc/dirtree/ext/d");
  });

  it("is not found when the folder is not in what was shared", async () => {
    sharing({ ref_id: "d" });
    apiClient.docs.dirLoadPublicFromDir.mockRejectedValue(makeApiError(404));

    await expect(load("elsewhere")).rejects.toMatchObject({ status: 404 });
  });
});

describe("the published folder, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext/d",
    pattern: "/publish/:externalId/:dirId",
    entityType: NamedEntityTag.DIR,
    loaderData: {
      externalId: "ext",
      dirLoad: aDirLoad(
        aDir("d", "Recipes", null),
        [],
        [
          aDocEntry("10", "Bread", {
            created: "2026-06-01T09:00:00Z",
            modified: "2026-06-02T09:00:00Z",
          }),
        ],
      ),
      publishedRootDirRefId: "d",
      allTags: [],
      returnLocation: undefined,
    },
    shows: "Bread",
    notFound: "Could not find published folder d!",
    error: "There was an error loading published folder d! Please try again!",
  });
});
