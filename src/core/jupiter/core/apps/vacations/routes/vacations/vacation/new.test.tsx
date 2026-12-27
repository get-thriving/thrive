import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { locationOf } from "#/core/testing/route-cases";
import * as page from "#/core/apps/vacations/routes/vacations/vacation/new";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/vacations/vacation/new";
const FORM = { name: "Lisbon", startDate: "2026-07-01", endDate: "2026-07-08" };

describe("the new vacation page", () => {
  it("makes the vacation and opens it", async () => {
    apiClient.vacations.vacationCreate.mockResolvedValue({
      new_vacation: { ref_id: "5" },
    } as never);

    const result = await page.action(actionArgs(PATH, FORM));

    expect(apiClient.vacations.vacationCreate).toHaveBeenCalledWith({
      name: "Lisbon",
      start_date: "2026-07-01",
      end_date: "2026-07-08",
    });
    expect(locationOf(result)).toBe("/app/workspace/apps/vacations/vacation/5");
  });

  it("comes back to make another", async () => {
    apiClient.vacations.vacationCreate.mockResolvedValue({
      new_vacation: { ref_id: "5" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/vacation\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.vacations.vacationCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("end_date", "Before the start")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new vacation page, shown", () => {
  it("posts the vacation to make", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {},
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Ski week");
    await user.type(screen.getByLabelText("Start Date"), "2027-01-10");
    await user.type(screen.getByLabelText("End Date"), "2027-01-17");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        name: "Ski week",
        startDate: "2027-01-10",
        endDate: "2027-01-17",
      });
  });

  it("starts at the name, and makes the vacation and the next one on Enter", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {},
      action: posts.action,
    });

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveFocus();
    expect(
      screen.getByText("↵ creates and starts the next · ⌘↵ creates and opens"),
    ).toBeTruthy();
    await user.type(name, "Fresh{Enter}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-and-another", name: "Fresh" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the vacation! Please try again!",
  });
});
