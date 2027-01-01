import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { InitiativeMeasureRole } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import * as page from "#/core/apps/initiatives/routes/initiatives/$id/measures/$measureId";
import {
  aGymEntry,
  aWeightEntry,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { renderRoute } from "#/core/testing/render";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const INITIATIVE = "/app/workspace/apps/initiatives/1";
const PATH = `${INITIATIVE}/measures/11`;
const PATTERN = "/app/workspace/apps/initiatives/:id/measures/:measureId";
const PARAMS = { id: "1", measureId: "11" };

describe("the target page's loader", () => {
  it("finds the target in the initiative", async () => {
    apiClient.initiatives.initiativeLoad.mockResolvedValue({
      initiative: anInitiative("1", "Health"),
      measures: [aGymEntry(), aWeightEntry()],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      entry: { measure: { ref_id: "11" } },
    });
  });

  it("is not found when it is not there", async () => {
    apiClient.initiatives.initiativeLoad.mockResolvedValue({
      initiative: anInitiative("1", "Health"),
      measures: [aGymEntry()],
    } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the target page's action", () => {
  const TARGET = aWeightEntry().measure.target;
  const ROLE_ROW = { intent: "row", row: "role", role: "effort" };

  it.each([
    [
      ROLE_ROW,
      { role: { should_change: true, value: "effort" } },
      { target: { should_change: false } },
    ],
    [
      { intent: "row", row: "target", target: JSON.stringify(TARGET) },
      { target: { should_change: true, value: TARGET } },
      { role: { should_change: false } },
    ],
  ])("saves only the row %o", async (form, changed, kept) => {
    apiClient.initiatives.initiativeMeasureUpdate.mockResolvedValue({
      updated_measure: { ref_id: "11" },
    } as never);

    expect(await page.action(actionArgs(PATH, form, PARAMS))).toEqual({
      theType: "no-error-some-data",
      data: { updated_measure: { ref_id: "11" } },
    });
    expect(
      apiClient.initiatives.initiativeMeasureUpdate,
    ).toHaveBeenLastCalledWith({ ref_id: "11", ...changed, ...kept });
  });

  it("says what the WebAPI refused", async () => {
    const refused = makeApiError(422, validationErrorBody("target", "No"));
    apiClient.initiatives.initiativeMeasureUpdate.mockRejectedValue(refused);
    apiClient.initiatives.initiativeMeasureRemove.mockRejectedValue(refused);

    for (const form of [ROLE_ROW, { intent: "remove" }]) {
      expect(await page.action(actionArgs(PATH, form, PARAMS))).toMatchObject({
        theType: "some-error-no-data",
      });
    }
  });

  it.each([
    ["archive", "initiativeMeasureArchive"],
    ["remove", "initiativeMeasureRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `initiatives.${method}`,
      with: { ref_id: "11" },
      to: INITIATIVE,
    });
  });
});

describe("the target page", () => {
  function show(entry: InitiativeMeasureEntry) {
    const posts = recordPosts({ theType: "no-error-some-data", data: {} });
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: { initiative: anInitiative("1", "Health"), entry },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("is known by what it is of", () => {
    const label = (loaderData: unknown) =>
      (page.handle.label as (args: unknown) => string)({ loaderData });
    expect(label({ entry: aWeightEntry() })).toBe("Weight");
    expect(label({ entry: { ...aWeightEntry(), metric: null } })).toBe(
      "Target",
    );
    expect(label(undefined)).toBe("Target");
  });

  it("saves the role in place, and leads to what it is of", async () => {
    const { user, posts } = show(aWeightEntry());

    await user.click(await screen.findByRole("button", { name: "Effort" }));
    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "row",
        row: "role",
        role: InitiativeMeasureRole.EFFORT,
      });
    expect(
      screen.getByRole("link", { name: "Open the metric" }),
    ).toHaveAttribute("href", "/app/workspace/apps/metrics/21");
  });

  it("saves the target once the typing stops, if it is one", async () => {
    const { posts } = show(aWeightEntry());

    const value = await screen.findByLabelText("Value 2");
    fireEvent.change(value, { target: { value: "95" } });
    expect(await screen.findByRole("alert", { name: "" })).toBeTruthy();
    await expect
      .poll(() => screen.queryByText(/It should not go back, from 90 to 95/u))
      .toBeTruthy();
    expect(posts.all).toEqual([]);

    fireEvent.change(value, { target: { value: "84" } });
    await expect.poll(() => posts.last()?.row).toBe("target");
    expect(JSON.parse(posts.last()!.target as string)).toMatchObject({
      checkpoints: [{ value: 90 }, { value: 84 }],
      hold_for_months: 3,
    });
    expect(posts.all).toHaveLength(1);
  });

  it("saves a choice at once", async () => {
    const { user, posts } = show(aGymEntry());

    await user.click(
      await screen.findByRole("button", { name: "Number of times" }),
    );
    await expect.poll(() => posts.last()?.row).toBe("target");
    expect(JSON.parse(posts.last()!.target as string).kind).toBe("times");
  });

  it("says so of what can't be seen any more", async () => {
    show({ ...aWeightEntry(), metric: null, progress: null });

    expect(
      await screen.findByText(/This is about a metric you can no longer see/u),
    ).toBeTruthy();
    expect(screen.queryByLabelText("Value 1")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find target #11!",
    error: "There was an error loading target #11! Please try again!",
  });
});
