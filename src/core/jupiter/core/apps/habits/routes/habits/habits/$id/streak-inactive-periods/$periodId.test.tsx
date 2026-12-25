import { AccessLevel } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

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
  it("saves the break and goes back to the habit", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "Ill",
        startDate: "2026-06-01",
        endDate: "2026-06-08",
      },
      calls: "habits.habitStreakInactivePeriodUpdate",
      with: {
        ref_id: "p1",
        name: "Ill",
        start_date: "2026-06-01",
        end_date: "2026-06-08",
      },
      to: HABIT,
    });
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

  it("saves the break", async () => {
    const { user, posts } = show({});

    const name = await screen.findByLabelText("Name");
    expect(name).toHaveValue("Down with a cold");
    expect(screen.getByLabelText("Start")).toHaveValue("2026-06-01");
    expect(screen.getByLabelText("End")).toHaveValue("2026-06-05");
    await user.clear(name);
    await user.type(name, "Flu");
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "update",
        name: "Flu",
        startDate: "2026-06-01",
        endDate: "2026-06-05",
      });
  });

  it("changes nothing of a break of an archived habit", async () => {
    show({ archived: true });

    expect(await screen.findByLabelText("Name")).toBeDisabled();
  });

  it("changes nothing for someone who may only read the habit", async () => {
    show({}, SICK, AccessLevel.READER);

    expect(await screen.findByLabelText("Name")).toBeDisabled();
  });

  it("changes nothing of an archived break", async () => {
    show({}, { ...SICK, archived: true });

    expect(await screen.findByLabelText("Name")).toBeDisabled();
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
