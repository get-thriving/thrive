import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ADate, EntityLink, InboxTaskName } from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { aCircle, anOccasion, aPerson } from "#/core/apps/prm/testing/prm";
import { PERSON_OCCASION } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import * as page from "#/core/apps/prm/routes/prm/persons";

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

    expect(
      await page.loader(loaderArgs("/app/workspace/apps/prm/persons")),
    ).toEqual({
      entries: [{ person: { ref_id: "1" } }],
      allCircles: [{ ref_id: "c1" }],
      allTags: [],
      personInboxTasks: [],
    });
    expect(apiClient.inboxTasks.inboxTaskFind).toHaveBeenCalledWith(
      expect.objectContaining({
        filter_namespace: ["Occasion:std", "Person:std"],
      }),
    );
  });

  it("does not load again when going from one person to another", () => {
    expect(
      page.shouldRevalidate({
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
      page.shouldRevalidate({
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

describe("the persons page, shown", () => {
  const PATH = "/app/workspace/apps/prm/persons";
  const FRIENDS = aCircle("f", "Friends");
  const TAG = aTag("t", "Close");

  function anEntry(refId: string, name: string, rest: object = {}) {
    return {
      person: aPerson(refId),
      contact: { ref_id: `c${refId}`, name },
      owner: { ref_id: "1", name: "Ada" },
      circle_ref_ids: [],
      tags: [],
      ...rest,
    };
  }

  const ENTRIES = [
    anEntry("1", "Grace", {
      circle_ref_ids: ["f", "gone"],
      person: aPerson("1", {
        catch_up_params: {
          period: RecurringTaskPeriod.MONTHLY,
          eisen: Eisen.IMPORTANT,
          difficulty: Difficulty.EASY,
        },
      }),
    }),
    anEntry("2", "Alan", { tags: [TAG] }),
  ];

  const BIRTHDAY = anInboxTask("9", {
    owner: `${PERSON_OCCASION}:9` as EntityLink,
    name: "Send a birthday card" as InboxTaskName,
    due_date: "2026-06-20" as ADate,
  });

  function show(
    options: { path?: string; phone?: boolean; entries?: object[] } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: options.path ?? PATH,
      pattern: PATH,
      phone: options.phone,
      loaderData: {
        entries: options.entries ?? ENTRIES,
        allCircles: [FRIENDS],
        allTags: [TAG],
        personInboxTasks: [
          { inbox_task: BIRTHDAY, occasion: anOccasion("9", "20 Jun") },
        ],
      },
      routes: [
        {
          path: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          action: posts.action,
        },
      ],
    });
    return { ...rendered, posts };
  }

  it("lists the persons, with their circles and catch ups, and the birthdays coming", async () => {
    show();

    expect(
      (await screen.findByRole("link", { name: /Grace/u })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/apps/prm/persons/1");
    expect(screen.getByText(/Friends/u)).toBeTruthy();
    expect(screen.getByText(/Close/u)).toBeTruthy();
    expect(screen.getByText(/Send a birthday card/u)).toBeTruthy();
  });

  it("marks a person whose tasks wait for a sync", async () => {
    show({
      entries: [
        anEntry("1", "Grace", {
          person: aPerson("1", {
            sync_pending_since: "2026-06-02T09:00:00Z" as never,
          }),
        }),
        anEntry("2", "Alan"),
      ],
    });

    await screen.findByRole("link", { name: /Grace/u });
    expect(
      [...document.querySelectorAll("[data-person-sync-pending]")].map((chip) =>
        chip.getAttribute("data-person-sync-pending"),
      ),
    ).toEqual(["1"]);
  });

  it("marks a birthday's task done", async () => {
    const { user, posts } = show();

    await screen.findByText(/Send a birthday card/u);
    await user.click(screen.getAllByRole("button", { name: "Mark done" })[0]);

    await expect
      .poll(() => posts.last())
      .toMatchObject({ id: "9", status: InboxTaskStatus.DONE });
  });

  it.each([
    ["circles", "f", /Grace/u, /Alan/u],
    ["tags", "t", /Alan/u, /Grace/u],
  ])(
    "shows only the persons in the %s picked",
    async (filter, refId, shown, hidden) => {
      show({ path: `${PATH}?persons[${filter}]=${refId}` });

      expect(await screen.findByRole("link", { name: shown })).toBeTruthy();
      expect(screen.queryByRole("link", { name: hidden })).toBeNull();
    },
  );

  it("puts the persons and the tasks on tabs on a phone", async () => {
    const { user } = show({ phone: true });

    expect(await screen.findByRole("link", { name: /Grace/u })).toBeTruthy();
    await user.click(screen.getByRole("tab", { name: "Tasks" }));

    expect(await screen.findByText(/Send a birthday card/u)).toBeTruthy();
  });

  it("says to make one when there are none", async () => {
    show({ entries: [] });

    expect(
      await screen.findByText(
        "There are no persons to show with the current filters. You can create a new person.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the PRM! Please try again!",
  });
});
