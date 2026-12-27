import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  Difficulty,
  Eisen,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/prm/routes/prm/persons/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/prm/persons/new";

describe("the new person page", () => {
  it("loads the circles and how many a person may be in", async () => {
    apiClient.prm.circleFind.mockResolvedValue({
      circles: [{ ref_id: "c1" }],
    } as never);
    apiClient.prm.personLoadSettings.mockResolvedValue({
      max_circles_per_person: 3,
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      allCircles: [{ ref_id: "c1" }],
      maxCirclesPerPerson: 3,
    });
  });

  it("adds a person to catch up with every month", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        name: "Ada",
        circleRefIds: "c1,c2",
        catchUpPeriod: RecurringTaskPeriod.MONTHLY,
        catchUpEisen: Eisen.IMPORTANT,
        catchUpDifficulty: Difficulty.EASY,
        catchUpActionableFromDay: "1",
        catchUpDueAtDay: "",
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      calls: "prm.personCreate",
      with: {
        name: "Ada",
        circle_ref_ids: ["c1", "c2"],
        catch_up_period: RecurringTaskPeriod.MONTHLY,
        catch_up_eisen: Eisen.IMPORTANT,
        catch_up_difficulty: Difficulty.EASY,
        catch_up_actionable_from_day: 1,
        catch_up_actionable_from_month: undefined,
        catch_up_due_at_day: undefined,
        catch_up_due_at_month: undefined,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      },
      returns: { new_person: { ref_id: "1" } },
      to: "/app/workspace/apps/prm/persons/1",
    });
  });

  it("adds a person with no catching up, and nothing to schedule", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        name: "Ada",
        circleRefIds: "",
        catchUpPeriod: "none",
        catchUpEisen: Eisen.IMPORTANT,
        schedulability: Schedulability.SCHEDULABLE,
      },
      calls: "prm.personCreate",
      with: expect.objectContaining({
        circle_ref_ids: [],
        catch_up_period: undefined,
        catch_up_eisen: undefined,
        schedulability: Schedulability.NOT_SCHEDULABLE,
      }),
      returns: { new_person: { ref_id: "1" } },
      to: "/app/workspace/apps/prm/persons/1",
    });
  });

  it("comes back to add another", async () => {
    apiClient.prm.personCreate.mockResolvedValue({
      new_person: { ref_id: "1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, {
        intent: CREATE_AND_ANOTHER_INTENT,
        name: "Ada",
        catchUpPeriod: "none",
      }),
    );

    expect(locationOf(result)).toMatch(/persons\/new\?/u);
  });
});

describe("the new person page, shown", () => {
  it("posts the person to make", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: { allCircles: [], maxCirclesPerPerson: 3 },
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Grace");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Grace" });
  });

  it("makes it and starts the next one on ↵, from the name, which has the focus", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: { allCircles: [], maxCirclesPerPerson: 3 },
      action: posts.action,
    });

    const name = await screen.findByLabelText("Name");
    expect(name).toHaveFocus();
    await user.type(name, "Grace{Enter}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-and-another", name: "Grace" });
    expect(posts.all).toHaveLength(1);
  });

  it("makes it and opens it on ⌘↵", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: { allCircles: [], maxCirclesPerPerson: 3 },
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Grace");
    await user.keyboard("{Control>}{Enter}{/Control}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Grace" });
  });

  it("keeps the rest of a person under More fields", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: { allCircles: [], maxCirclesPerPerson: 3 },
      action: recordPosts().action,
    });

    const more = await screen.findByRole("button", { name: "More fields" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    await user.click(more);

    expect(
      screen.getByRole("button", { name: "Fewer fields" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("opens the rest when the WebAPI refused one of them", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: { allCircles: [], maxCirclesPerPerson: 3 },
      action: recordPosts({
        theType: "some-error-no-data",
        globalError: null,
        fieldErrors: { "/circle_ref_ids": "Nope" },
      }).action,
    });

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(
      await screen.findByRole("button", { name: "Fewer fields" }),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the person! Please try again!",
  });
});
