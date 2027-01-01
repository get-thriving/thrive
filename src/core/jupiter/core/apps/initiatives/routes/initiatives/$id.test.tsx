import type { InitiativeLoadResult } from "@jupiter/webapi-client";
import { InitiativeStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import * as page from "#/core/apps/initiatives/routes/initiatives/$id";
import {
  aGymEntry,
  aWeightEntry,
  anInitiative,
  anInitiativeLoad,
} from "#/core/apps/initiatives/testing/initiative";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { renderRoute } from "#/core/testing/render";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  noTagsOrContacts,
  withSummaries,
} from "#/core/testing/route-cases";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/initiatives/1";
const PATTERN = "/app/workspace/apps/initiatives/:id";
const PARAMS = { id: "1" };
const LIST = "/app/workspace/apps/initiatives";

describe("the initiative page's loader", () => {
  it("loads the initiative and how its targets are going", async () => {
    withSummaries([], {
      aspects: null,
      chapters: null,
      goals: null,
      milestones: null,
    });
    noTagsOrContacts();
    const load = anInitiativeLoad(anInitiative("1", "Health"), {
      measures: [aWeightEntry()],
    });
    apiClient.initiatives.initiativeLoad.mockResolvedValue(load as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      initiative: { name: "Health" },
      measures: [{ measure: { ref_id: "11" } }],
      location: null,
      note: null,
      lifePlan: null,
      allAspects: [],
      allMilestones: [],
    });
  });

  it("is not found for one that is not there", async () => {
    withSummaries();
    noTagsOrContacts();
    apiClient.initiatives.initiativeLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the initiative page's action", () => {
  const ROW = { intent: "row", row: "name", name: "Body" };

  it("saves one row, and stays on the initiative", async () => {
    apiClient.initiatives.initiativeUpdate.mockResolvedValue({
      updated_initiative: { ref_id: "1" },
    } as never);

    expect(await page.action(actionArgs(PATH, ROW, PARAMS))).toEqual({
      theType: "no-error-some-data",
      data: { updated_initiative: { ref_id: "1" } },
    });
    expect(apiClient.initiatives.initiativeUpdate).toHaveBeenLastCalledWith(
      expect.objectContaining({
        ref_id: "1",
        name: { should_change: true, value: "Body" },
        status: { should_change: false },
      }),
    );
  });

  it("says what the WebAPI refused", async () => {
    const refused = makeApiError(422, validationErrorBody("name", "Too long"));
    apiClient.initiatives.initiativeUpdate.mockRejectedValue(refused);
    apiClient.initiatives.initiativeArchive.mockRejectedValue(refused);

    for (const form of [ROW, { intent: "archive" }]) {
      expect(await page.action(actionArgs(PATH, form, PARAMS))).toMatchObject({
        theType: "some-error-no-data",
      });
    }
  });

  it("adds a note", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Initiative:std:1", content: [] },
      to: PATH,
    });
  });

  it.each([
    ["archive", "initiativeArchive"],
    ["remove", "initiativeRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `initiatives.${method}`,
      with: { ref_id: "1" },
      to: LIST,
    });
  });
});

describe("what the initiative page loads again", () => {
  const after = (row: string) => {
    const formData = new FormData();
    formData.set("intent", "row");
    formData.set("row", row);
    const at = new URL(`https://thrive.example${PATH}`);
    return page.shouldRevalidate({
      currentUrl: at,
      nextUrl: at,
      currentParams: PARAMS,
      nextParams: PARAMS,
      formMethod: "POST",
      formAction: PATH,
      formData,
      actionResult: { theType: "no-error-some-data", data: {} },
      defaultShouldRevalidate: true,
    } as never);
  };

  it("is nothing for a row that shows what it saved", () => {
    expect(after("name")).toBe(false);
    expect(after("key")).toBe(false);
    expect(after("life-plan")).toBe(false);
  });

  it("is all of it when how the targets are going may have changed", () => {
    expect(after("dates")).toBe(true);
    expect(after("status")).toBe(true);
  });
});

function show(
  overrides: Partial<InitiativeLoadResult> = {},
  options: { phone?: boolean } = {},
) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const load = anInitiativeLoad(anInitiative("1", "Health"), {
    measures: [aWeightEntry(), aGymEntry()],
    ...overrides,
  });
  const rendered = renderRoute(page, {
    path: PATH,
    pattern: PATTERN,
    loaderData: {
      ...load,
      location: null,
      note: load.note ?? null,
      lifePlan: aLifePlan(),
      allAspects: [anAspect("1", "Life", null)],
      allChapters: [],
      allGoals: [],
      allMilestones: [],
      allTags: [],
      allContacts: [],
    },
    action: posts.action,
    phone: options.phone,
  });
  return { ...rendered, posts };
}

const isBefore = (first: Element, second: Element) =>
  (first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING) !==
  0;

describe("the initiative page", () => {
  it("has its outcomes, then its efforts, each led to where one is added", async () => {
    show();

    const outcome = await screen.findByRole("link", { name: /Weight/u });
    const effort = screen.getByRole("link", { name: /Go to the gym/u });
    expect(isBefore(outcome, effort)).toBe(true);
    expect(screen.getByText("where it should be today")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Add outcome" })).toHaveAttribute(
      "href",
      `${PATH}/measures/new?role=outcome`,
    );
    expect(screen.getByRole("link", { name: "Add effort" })).toHaveAttribute(
      "href",
      `${PATH}/measures/new?role=effort`,
    );
  });

  it("has how it is going before its properties on a phone", async () => {
    show({}, { phone: true });

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(isBefore(screen.getByRole("link", { name: /Weight/u }), name)).toBe(
      true,
    );
  });

  it("says what goes where when it has none", async () => {
    show({ measures: [] });

    expect(
      await screen.findByText(/^What should be different by the end/u),
    ).toBeTruthy();
    expect(screen.getByText(/^What you do for it/u)).toBeTruthy();
    expect(screen.queryByText("where it should be today")).toBeNull();
  });

  it("saves a status in place", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Finished" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ row: "status", status: InitiativeStatus.FINISHED });
  });

  it("offers a note until there is one", async () => {
    const { unmount } = show();
    expect(
      await screen.findByRole("button", { name: "Create Note" }),
    ).toBeTruthy();
    unmount();

    show({ note: aNote() });
    await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByRole("button", { name: "Create Note" })).toBeNull();
  });

  it("can't be changed once it is archived", async () => {
    show({ initiative: anInitiative("1", "Health", { archived: true }) });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find initiative #1!",
    error: "There was an error loading initiative #1! Please try again!",
  });
});
