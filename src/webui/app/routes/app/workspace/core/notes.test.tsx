// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { loader } from "~/routes/app/workspace/core/notes";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the notes list", () => {
  it("loads the notes and the kinds of entity a note can hang off", async () => {
    apiClient.notes.noteFind.mockResolvedValue({
      notes: [{ ref_id: "n" }],
    } as never);
    apiClient.notes.noteLoadSettings.mockResolvedValue({
      allowed_note_owner_entity_types: [
        NamedEntityTag.DOC,
        NamedEntityTag.CHORE,
      ],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/core/notes"))).toEqual({
      notes: [{ ref_id: "n" }],
      noteOwnerFilterTags: [NamedEntityTag.DOC, NamedEntityTag.CHORE],
    });
    expect(apiClient.notes.noteFind).toHaveBeenCalledWith(
      expect.objectContaining({ allow_archived: false }),
    );
  });
});
