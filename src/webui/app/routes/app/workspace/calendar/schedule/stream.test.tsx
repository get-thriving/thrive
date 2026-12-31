import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { aStream } from "@jupiter/core/apps/schedule/testing/schedule";
import { aTag } from "@jupiter/core/common/sub/tags/testing/tag";

import * as page from "~/routes/app/workspace/calendar/schedule/stream";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the schedule streams list", () => {
  it("loads the streams with their tags, and the tags to filter by", async () => {
    apiClient.schedule.scheduleStreamFind.mockResolvedValue({
      entries: [{ schedule_stream: { ref_id: "s" } }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t" }],
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/calendar/schedule/stream")),
    ).toEqual({
      entries: [{ schedule_stream: { ref_id: "s" } }],
      allTags: [{ ref_id: "t" }],
    });
    expect(apiClient.schedule.scheduleStreamFind).toHaveBeenCalledWith({
      allow_archived: false,
      include_notes: false,
      include_tags: true,
    });
  });
});

describe("the schedule streams list, shown", () => {
  const LIST = "/app/workspace/calendar/schedule/stream";
  const WORK = aTag("t1", "Work");
  const ENTRIES = [
    {
      schedule_stream: aStream("s", "Personal"),
      tags: [],
      owner: { ref_id: "1" },
    },
    {
      schedule_stream: aStream("w", "Office"),
      tags: [WORK],
      owner: { ref_id: "2", name: "Bob" },
    },
  ];

  function show(query = "") {
    return renderRoute(page, {
      path: `${LIST}${query}`,
      pattern: LIST,
      loaderData: { entries: ENTRIES, allTags: [WORK, aTag("t2", "Home")] },
    });
  }

  it("links each stream, and both kinds of new one", async () => {
    show("?date=2026-06-15");

    expect(
      await screen.findByRole("link", { name: /Personal/u }),
    ).toHaveAttribute("href", `${LIST}/s?date=2026-06-15`);
    expect(screen.getByRole("link", { name: /Office/u })).toBeTruthy();
    expect(screen.getByRole("link", { name: "New External" })).toHaveAttribute(
      "href",
      `${LIST}/new-external?date=2026-06-15`,
    );
  });

  it("shows only the streams with the tags picked", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Tags" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: /Work/u,
      }),
    );

    await expect
      .poll(() => screen.queryByRole("link", { name: /Personal/u }))
      .toBeNull();
    expect(screen.getByRole("link", { name: /Office/u })).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: LIST,
    error: "There was an error loading calendar streams!",
  });
});
