// The cases a page that picks inbox tasks to add to a time plan shares, for
// the test of each such page (ADR 0027):
//
//   describeTaskPickerPage({
//     page, path: PATH, pattern: "/app/workspace/apps/time-plans/:id/...",
//     panelId: "time-plan-add-from-habit-inbox-tasks",
//     loaderData: ({ timePlan, activities, tasks }) => ({ ... }),
//     ...
//   });
//
// The page is of plan `tp`, and maybe for its activity `a` (a make progress
// and a stretch); its loader gives the tasks: one that is actionable now, one
// in ten days, and one the plan has as activity `b` already.
import type { InboxTask, TimePlanActivity } from "@jupiter/webapi-client";
import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { type RouteModule, renderRoute } from "#/core/testing/render";

export interface TaskPickerLoad {
  archived: boolean;
  /** The activity the page is for, which may not be among `activities`. */
  activityRefId: string;
  timePlan: ReturnType<typeof aTimePlan>;
  activities: TimePlanActivity[];
  tasks: InboxTask[];
}

export interface TaskPickerPage {
  page: RouteModule;
  /** The page's address, for plan `tp` and its activity `a`. */
  path: string;
  /** The route's path, with its params. */
  pattern: string;
  /** The id of the panel the filters are of. */
  panelId: string;
  /**
   * What the activity of the page is for, such as `Habit:std:e`, for a page
   * that starts from its activity's kind and feasability. Left out, the page
   * is for the whole plan, and starts from a finish.
   */
  target?: string;
  /** Whose the tasks are, as an entity link. Left out, a todo's each. */
  taskOwner?: string;
  /** What the loader gives, around the plan, its activities and the tasks. */
  loaderData: (load: TaskPickerLoad) => unknown;
  /** The feasability when there is no activity to start from. */
  defaultFeasability: TimePlanActivityFeasability;
  /** The buttons the page posts with. */
  buttons: string[];
  /** Where the page goes back to. */
  closeTo: string;
  /** Where its error boundary goes back to. */
  errorCloseTo: string;
}

/** Shows the page of `about`, for the activity `activityRefId` of the plan. */
export function showTaskPicker(
  about: TaskPickerPage,
  options: {
    archived?: boolean;
    at?: string;
    phone?: boolean;
    activityRefId?: string;
  } = {},
) {
  const archived = options.archived ?? false;
  return renderRoute(about.page, {
    path: options.at ?? about.path,
    pattern: about.pattern,
    phone: options.phone,
    loaderData: about.loaderData({
      archived,
      activityRefId: options.activityRefId ?? "a",
      timePlan: aTimePlan("tp", { archived }),
      activities: [
        anActivity("a", about.target ?? "TodoTask:std:99", {
          kind: TimePlanActivityKind.MAKE_PROGRESS,
          feasability: TimePlanActivityFeasability.STRETCH,
        }),
        anActivity("b", "InboxTask:std:3"),
      ],
      tasks: [
        anInboxTask("1", { name: "Now" as never }),
        anInboxTask("2", {
          name: "In ten days" as never,
          actionable_date: DateTime.now()
            .plus({ days: 10 })
            .toISODate() as never,
        }),
        anInboxTask("3", { name: "Planned already" as never }),
      ].map((task) =>
        about.taskOwner === undefined
          ? task
          : { ...task, owner: about.taskOwner as never },
      ),
    }),
  });
}

/** The value of the input named `name`. */
export function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

export function describeTaskPickerPage(about: TaskPickerPage) {
  describe("the page", () => {
    it("lists the tasks actionable this week that are not in the plan", async () => {
      showTaskPicker(about);

      expect(await screen.findByText("Now")).toBeTruthy();
      expect(screen.queryByText("In ten days")).toBeNull();
      expect(screen.queryByText("Planned already")).toBeNull();
    });

    it("lists those of the month, when asked", async () => {
      const { user } = showTaskPicker(about);

      await user.click(
        await screen.findByRole("combobox", { name: "Actionable" }),
      );
      await user.click(screen.getByRole("option", { name: "One Month" }));

      expect(await screen.findByText("In ten days")).toBeTruthy();
    });

    it("keeps to the time asked for in the address", async () => {
      showTaskPicker(about, {
        at: `${about.path}&${about.panelId}%5Bactionable-time%5D=one-month`,
      });

      expect(await screen.findByText("In ten days")).toBeTruthy();
    });

    if (about.target !== undefined) {
      it("starts from the activity's kind and feasability", async () => {
        showTaskPicker(about);

        await screen.findByText("Now");
        expect(field("kind")).toHaveValue(TimePlanActivityKind.MAKE_PROGRESS);
        expect(field("feasability")).toHaveValue(
          TimePlanActivityFeasability.STRETCH,
        );
      });
    }

    it("starts from a finish when there is no activity to start from", async () => {
      showTaskPicker(about, { activityRefId: "gone" });

      await screen.findByText("Now");
      expect(field("kind")).toHaveValue(TimePlanActivityKind.FINISH);
      expect(field("feasability")).toHaveValue(about.defaultFeasability);
    });

    it("picks the tasks to add, and unpicks them", async () => {
      const { user } = showTaskPicker(about);

      await user.click(await screen.findByText("Now"));
      expect(field("targetInboxTaskRefIds")).toHaveValue("1");
      await user.click(screen.getByText("Now"));
      expect(field("targetInboxTaskRefIds")).toHaveValue("");
    });

    it("posts with its buttons, and goes back to the activity", async () => {
      showTaskPicker(about);

      for (const name of about.buttons) {
        expect(await screen.findByRole("button", { name })).toBeEnabled();
      }
      expect(
        screen.getByRole("link", { name: "Close" }).getAttribute("href"),
      ).toBe(about.closeTo);
    });

    it("changes nothing in an archived plan", async () => {
      showTaskPicker(about, { archived: true });

      for (const name of about.buttons) {
        expect(await screen.findByRole("button", { name })).toBeDisabled();
      }
    });

    it("shows the same on a phone", async () => {
      showTaskPicker(about, { phone: true });

      expect(await screen.findByText("Now")).toBeTruthy();
    });

    it.each([
      [404, "Could not find time plan #tp!"],
      [500, "There was an error loading time plan #tp! Please try again!"],
    ])("says so when the plan fails with %i", async (status, message) => {
      renderRoute(about.page, {
        path: about.path,
        pattern: about.pattern,
        loader: () => {
          throw new Response("", { status });
        },
      });

      expect(await screen.findByText(message)).toBeTruthy();
      expect(
        screen.getByRole("link", { name: "Close" }).getAttribute("href"),
      ).toBe(about.errorCloseTo);
    });
  });
}
