// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader, shouldRevalidate } from "#/core/apps/prm/routes/prm/persons";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the persons page", () => {
  it("loads the persons, the circles and their tasks", async () => {
    apiClient.prm.personFind.mockResolvedValue({
      entries: [{ person: { ref_id: "1" } }],
    } as never);
    apiClient.prm.circleFind.mockResolvedValue({
      circles: [{ ref_id: "c1" }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.inboxTasks.inboxTaskFind.mockResolvedValue({
      entries: [],
    } as never);

    expect(await loader(loaderArgs("/app/workspace/apps/prm/persons"))).toEqual(
      {
        entries: [{ person: { ref_id: "1" } }],
        allCircles: [{ ref_id: "c1" }],
        allTags: [],
        personInboxTasks: [],
      },
    );
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({
        filter_namespace: ["Occasion:std", "Person:std"],
      }),
    );
  });

  it("does not load again when going from one person to another", () => {
    expect(
      shouldRevalidate({
        currentUrl: new URL(
          "http://localhost/app/workspace/apps/prm/persons/1",
        ),
        nextUrl: new URL("http://localhost/app/workspace/apps/prm/persons/2"),
        formMethod: undefined,
        defaultShouldRevalidate: true,
      } as never),
    ).toBe(false);
  });

  it("loads again after a form is sent", () => {
    expect(
      shouldRevalidate({
        currentUrl: new URL(
          "http://localhost/app/workspace/apps/prm/persons/1",
        ),
        nextUrl: new URL("http://localhost/app/workspace/apps/prm/persons"),
        formMethod: "POST",
        defaultShouldRevalidate: true,
      } as never),
    ).toBe(true);
  });
});
