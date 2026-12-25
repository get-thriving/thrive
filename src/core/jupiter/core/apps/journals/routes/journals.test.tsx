import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors } from "#/core/testing/route-page";
import { aJournal as someJournal } from "#/core/apps/journals/testing/journal";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/journals/routes/journals";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

vi.mock("#/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/apps/journals";

function aJournal(refId: string, ownerRefId: string, rightNow: string) {
  return {
    journal: {
      ref_id: refId,
      period: RecurringTaskPeriod.DAILY,
      right_now: rightNow,
    },
    owner: { ref_id: ownerRefId },
  };
}

describe("the journals page", () => {
  it("loads the journals, the settings and the tags", async () => {
    const entries = [aJournal("1", "ada", "2026-06-14")];
    apiClient.journals.journalFind.mockResolvedValue({ entries } as never);
    apiClient.journals.journalLoadSettings.mockResolvedValue({
      periods: [],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      entries,
      journalSettings: { periods: [] },
      allTags: [],
    });
  });

  it("opens the user's latest journal", async () => {
    apiClient.journals.journalFind.mockResolvedValue({
      entries: [
        aJournal("1", "ada", "2026-06-13"),
        aJournal("2", "ada", "2026-06-14"),
        aJournal("3", "bob", "2026-06-15"),
      ],
    } as never);
    apiClient.journals.journalLoadSettings.mockResolvedValue({} as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await page.loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBe(`${PATH}/2`);
  });

  it("opens nothing when there are no journals", async () => {
    apiClient.journals.journalFind.mockResolvedValue({ entries: [] } as never);
    apiClient.journals.journalLoadSettings.mockResolvedValue({} as never);
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);

    await page.loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBeUndefined();
  });
});

describe("the journals page, shown", () => {
  const FOCUS = aTag("t1", "focus");
  const GRACE = { ref_id: "2", name: "Grace Hopper" };
  const ENTRIES = [
    {
      journal: someJournal("w25"),
      owner: { ref_id: "1", name: "Ada" },
      tags: [FOCUS],
    },
    {
      journal: someJournal("jun", {
        period: RecurringTaskPeriod.MONTHLY,
        timeline: "2026/Q2/Jun",
      }),
      owner: GRACE,
      tags: null,
    },
  ];

  function show(
    options: { query?: string; entries?: unknown[]; phone?: boolean } = {},
  ) {
    return renderRoute(page, {
      path: `${PATH}${options.query ?? ""}`,
      pattern: PATH,
      phone: options.phone ?? true,
      loaderData: {
        entries: options.entries ?? ENTRIES,
        journalSettings: {
          periods: [
            RecurringTaskPeriod.WEEKLY,
            RecurringTaskPeriod.MONTHLY,
            RecurringTaskPeriod.QUARTERLY,
          ],
        },
        allTags: [FOCUS],
      },
      routes: [
        { path: `${PATH}/:id`, Component: () => <p>The journal page</p> },
      ],
    });
  }

  it("lists the journals by year and month, with whose they are", async () => {
    show();

    expect(await screen.findByRole("link", { name: /W25/u })).toBeTruthy();
    expect(screen.getByText("From @Grace Hopper")).toBeTruthy();
  });

  it("offers to make the journals of now that are missing", async () => {
    show();

    await screen.findByRole("link", { name: /W25/u });
    const links = screen
      .getAllByRole("link")
      .map((link) => link.getAttribute("href"));
    expect(links).toContain(
      "/app/workspace/apps/journals/new?initialPeriod=quarterly&initialRightNow=2026-06-15",
    );
    expect(links).not.toContain(
      "/app/workspace/apps/journals/new?initialPeriod=weekly&initialRightNow=2026-06-15",
    );
  });

  it("keeps the journals with the tags asked for, and offers to make none", async () => {
    show({ query: "?journals%5Btags%5D=t1" });

    expect(await screen.findByRole("link", { name: /W25/u })).toBeTruthy();
    expect(screen.queryByText("From @Grace Hopper")).toBeNull();
    expect(
      screen
        .getAllByRole("link")
        .map((link) => link.getAttribute("href"))
        .filter((href) => href?.includes("initialPeriod")),
    ).toEqual([]);
  });

  it("says where to start without journals", async () => {
    show({ entries: [] });

    expect(
      await screen.findByText(
        "There are no journals to show. You can create a new journal.",
      ),
    ).toBeTruthy();
  });

  it("opens the user's latest journal on a big screen", async () => {
    show({ phone: false });

    expect(await screen.findByText("The journal page")).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the journals! Please try again!",
  });
});
