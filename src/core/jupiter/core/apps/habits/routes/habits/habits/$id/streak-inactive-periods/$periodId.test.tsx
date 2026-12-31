import { AccessLevel } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import * as page from "#/core/apps/habits/routes/habits/habits/$id/streak-inactive-periods/$periodId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/habits/habits/1/streak-inactive-periods/p1";
const PARAMS = { id: "1", periodId: "p1" };
const HABIT = "/app/workspace/apps/habits/habits/1";

describe("the streak break page", () => {
  it.each([
    {
      row: "name",
      name: "Ill",
      startDate: "2026-06-01",
      endDate: "2026-06-05",
    },
    {
      row: "dates",
      name: "Down with a cold",
      startDate: "2026-06-01",
      endDate: "2026-06-08",
    },
  ])("saves the row $row, and stays", async (row) => {
    apiClient.habits.habitStreakInactivePeriodUpdate.mockResolvedValue(
      {} as never,
    );

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(
      apiClient.habits.habitStreakInactivePeriodUpdate,
    ).toHaveBeenCalledWith({
      ref_id: "p1",
      name: row.name,
      start_date: row.startDate,
      end_date: row.endDate,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.habits.habitStreakInactivePeriodUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("end_date", "Too early")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          {
            intent: "row",
            row: "dates",
            name: "Ill",
            startDate: "2026-06-08",
            endDate: "2026-06-01",
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it.each([
    ["archive", "habitStreakInactivePeriodArchive"],
    ["remove", "habitStreakInactivePeriodRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `habits.${method}`,
      with: { ref_id: "p1" },
      to: HABIT,
    });
  });
});

describe("the streak break page, shown", () => {
  const PATTERN =
    "/app/workspace/apps/habits/habits/:id/streak-inactive-periods/:periodId";
  const SICK = {
    ref_id: "p1",
    archived: false,
    name: "Down with a cold",
    habit_ref_id: "1",
    start_date: "2026-06-01",
    end_date: "2026-06-05",
  };

  function show(
    habit: object | undefined,
    period: object = SICK,
    level: AccessLevel = AccessLevel.OWNER,
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      action: posts.action,
      parentData:
        habit === undefined
          ? undefined
          : {
              id: "apps/habits/habits/$id",
              loaderData: {
                habit: { ref_id: "1", archived: false, ...habit },
                accessStatus: anAccessStatus("Habit:std:1", level),
                streakInactivePeriods: [period],
              },
            },
    });
    return { ...rendered, posts };
  }

  it("shows the break, with no Save", async () => {
    show({});

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Down with a cold",
    );
    expect(screen.getByLabelText("Start")).toHaveValue("2026-06-01");
    expect(screen.getByLabelText("End")).toHaveValue("2026-06-05");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("saves the name as its row, with the dates it has", async () => {
    const { user, posts } = show({});

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Flu{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "name",
        name: "Flu",
        startDate: "2026-06-01",
        endDate: "2026-06-05",
      });
  });

  it("saves the start and the end together, with the name it has", async () => {
    const { posts } = show({});

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(screen.getByLabelText("End"), {
      target: { value: "2026-06-09" },
    });

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "dates",
        name: "Down with a cold",
        startDate: "2026-06-01",
        endDate: "2026-06-09",
      });
  });

  it.each([
    ["2026-06-09", "The start is after the end"],
    ["", "An inactive period needs a start and an end"],
  ])("holds a start of %o", async (startDate, problem) => {
    const { posts } = show({});

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(screen.getByLabelText("Start"), {
      target: { value: startDate },
    });

    expect(await screen.findByText(new RegExp(problem, "u"))).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("holds a name that is not there", async () => {
    const { user, posts } = show({});

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "{Enter}");

    expect(
      await screen.findByText(/An inactive period needs a name/u),
    ).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("changes nothing of a break of an archived habit", async () => {
    show({ archived: true });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  it("changes nothing for someone who may only read the habit", async () => {
    show({}, SICK, AccessLevel.READER);

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  it("changes nothing of an archived break", async () => {
    show({}, { ...SICK, archived: true });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  it("says so when the break is not in the days the streak shows", async () => {
    show({}, { ...SICK, ref_id: "p2" });

    expect(
      await screen.findByText(
        "This inactive period is not in the current streak calendar dates.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find inactive period #p1!",
    error: "There was an error loading inactive period #p1! Please try again!",
  });
});
