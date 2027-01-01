import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import * as page from "#/core/apps/initiatives/routes/initiatives/$id/measures/new";
import { measureEntryFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import {
  aGymEntry,
  aPlaysEntry,
  aWeightEntry,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { renderRoute } from "#/core/testing/render";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const INITIATIVE = "/app/workspace/apps/initiatives/1";
const PATH = `${INITIATIVE}/measures/new`;
const PATTERN = "/app/workspace/apps/initiatives/:id/measures/new";
const PARAMS = { id: "1" };
const TARGET = aGymEntry().measure.target;
const FORM = {
  role: "effort",
  subject: "Habit:std:22",
  target: JSON.stringify(TARGET),
};

describe("the loader of the page that adds to an initiative", () => {
  function withInitiative() {
    apiClient.initiatives.initiativeLoad.mockResolvedValue({
      initiative: anInitiative("1", "Health"),
      measures: [aGymEntry()],
    } as never);
  }

  it("has all there is to pick, of the kinds with an app", async () => {
    withInitiative();
    withSummaries([WorkspaceFeature.CHORES], {
      metrics: [aWeightEntry().metric],
      smart_lists: null,
      habits: [aGymEntry().habit].map((habit) => ({
        ...habit,
        period: habit!.gen_params.period,
      })),
      big_plans: [],
      chores: null,
    });

    const data = await page.loader(loaderArgs(`${PATH}?role=effort`, PARAMS));

    expect(data).toMatchObject({
      role: "effort",
      facts: null,
      measures: [{ measure: { ref_id: "12" } }],
      subjects: [
        { tag: NamedEntityTag.METRIC, refId: "21", name: "Weight" },
        { tag: NamedEntityTag.HABIT, refId: "22", detail: "weekly" },
      ],
    });
    expect(data!.tags).not.toContain(NamedEntityTag.CHORE);
    expect(data!.tags).toHaveLength(4);
  });

  it("has what is known of what was picked", async () => {
    withInitiative();
    apiClient.habits.habitLoad.mockResolvedValue({
      habit: aGymEntry().habit,
    } as never);

    expect(
      await page.loader(
        loaderArgs(`${PATH}?role=boss&subject=Habit:std:22`, PARAMS),
      ),
    ).toMatchObject({ role: null, facts: { name: "Go to the gym" } });
  });

  it("is not found for an initiative that is not there", async () => {
    apiClient.initiatives.initiativeLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the action of the page that adds to an initiative", () => {
  it("adds it, and goes back to the initiative", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: FORM,
      calls: "initiatives.initiativeMeasureCreate",
      with: {
        initiative_ref_id: "1",
        role: "effort",
        subject: "Habit:std:22",
        target: TARGET,
      },
      to: INITIATIVE,
    });
  });

  it("says what the WebAPI refused", async () => {
    apiClient.initiatives.initiativeMeasureCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("subject", "Already there")),
    );

    expect(await page.action(actionArgs(PATH, FORM, PARAMS))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the page that adds to an initiative", () => {
  function show(entry: InitiativeMeasureEntry | null, role: string | null) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        initiative: anInitiative("1", "Health"),
        measures: [],
        role,
        facts: entry && measureEntryFacts(entry),
        tags: [NamedEntityTag.METRIC],
        subjects: [{ tag: NamedEntityTag.METRIC, refId: "21", name: "Weight" }],
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("starts with picking what to add", async () => {
    show(null, null);

    expect(
      await screen.findByRole("link", { name: /Weight/u }),
    ).toHaveAttribute("href", `${PATH}?subject=Metric%3Astd%3A21`);
  });

  it("opens on what its kind is best for, which can be changed", async () => {
    const { user, posts } = show(aPlaysEntry(), null);

    await user.click(await screen.findByRole("button", { name: "Effort" }));
    await user.click(screen.getByRole("button", { name: "Add effort" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        role: "effort",
        subject: "SmartList:std:25",
      });
    expect(JSON.parse(posts.last()!.target as string)).toEqual({
      kind: "smart-list",
      checkpoints: [{ value: 100, date: null }],
    });
  });

  it("opens on the role that was asked for", async () => {
    show(aPlaysEntry(), "effort");

    expect(
      await screen.findByRole("button", { name: "Add effort" }),
    ).toBeEnabled();
    expect(screen.getByRole("link", { name: "Pick another" })).toHaveAttribute(
      "href",
      `${PATH}?role=effort`,
    );
  });

  it("says what is missing until there is a target", async () => {
    show(aWeightEntry(), null);

    const add = await screen.findByRole("button", { name: "Add outcome" });
    expect(add).toBeDisabled();
    expect(screen.getByRole("status")).toHaveTextContent(
      "A target needs a number",
    );

    fireEvent.change(screen.getByLabelText("Value 1"), {
      target: { value: "85" },
    });
    expect(screen.queryByRole("status")).toBeNull();
    expect(screen.getByRole("button", { name: "Add outcome" })).toBeEnabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find what to add to the initiative!",
    error: "There was an error adding to the initiative! Please try again!",
  });
});
