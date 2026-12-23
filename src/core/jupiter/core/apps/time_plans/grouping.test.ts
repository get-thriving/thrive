import type { TimePlan } from "@jupiter/webapi-client";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  defaultTimePlanGrouping,
  parseTimePlanGrouping,
  resolveTimePlanGrouping,
  TIME_PLAN_GROUPING_PARAM,
  TIME_PLAN_PANEL_ID,
  TimePlanGrouping,
  timePlanGroupingIsAllowed,
} from "#/core/apps/time_plans/grouping";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const WITH_LIFE_PLAN = aWorkspace();
const WITHOUT_LIFE_PLAN = aWorkspace([WorkspaceFeature.LIFE_PLAN]);

function plan(period: RecurringTaskPeriod): TimePlan {
  return { period } as TimePlan;
}

describe("time plan grouping", () => {
  it("rides along in the URL as a section filter of the time plan", () => {
    expect(TIME_PLAN_PANEL_ID).toBe("time-plan");
    expect(TIME_PLAN_GROUPING_PARAM).toContain("time-plan");
    expect(TIME_PLAN_GROUPING_PARAM).toContain("grouping");
  });

  it("reads a grouping it knows, and nothing else", () => {
    expect(parseTimePlanGrouping("by-aspect")).toBe(TimePlanGrouping.BY_ASPECT);
    expect(parseTimePlanGrouping("by-colour")).toBeUndefined();
    expect(parseTimePlanGrouping(null)).toBeUndefined();
    expect(parseTimePlanGrouping(undefined)).toBeUndefined();
  });

  it("groups by aspect only where the life plan is open", () => {
    for (const grouping of Object.values(TimePlanGrouping)) {
      expect(timePlanGroupingIsAllowed(grouping, WITH_LIFE_PLAN)).toBe(true);
      expect(timePlanGroupingIsAllowed(grouping, WITHOUT_LIFE_PLAN)).toBe(
        grouping === TimePlanGrouping.MERGED,
      );
    }
  });

  it("groups longer plans more finely by default", () => {
    expect(
      [
        RecurringTaskPeriod.DAILY,
        RecurringTaskPeriod.WEEKLY,
        RecurringTaskPeriod.MONTHLY,
        RecurringTaskPeriod.QUARTERLY,
        RecurringTaskPeriod.YEARLY,
      ].map((period) => defaultTimePlanGrouping(WITH_LIFE_PLAN, plan(period))),
    ).toEqual([
      TimePlanGrouping.MERGED,
      TimePlanGrouping.MERGED,
      TimePlanGrouping.BY_ASPECT,
      TimePlanGrouping.BY_ASPECT_AND_GOALS,
      TimePlanGrouping.BY_ASPECT_AND_GOALS,
    ]);
    expect(
      defaultTimePlanGrouping(
        WITHOUT_LIFE_PLAN,
        plan(RecurringTaskPeriod.YEARLY),
      ),
    ).toBe(TimePlanGrouping.MERGED);
  });

  it("uses what the URL asks for when it is on offer, the default otherwise", () => {
    const yearly = plan(RecurringTaskPeriod.YEARLY);

    expect(resolveTimePlanGrouping("merged", WITH_LIFE_PLAN, yearly)).toBe(
      TimePlanGrouping.MERGED,
    );
    expect(resolveTimePlanGrouping(null, WITH_LIFE_PLAN, yearly)).toBe(
      TimePlanGrouping.BY_ASPECT_AND_GOALS,
    );
    expect(
      resolveTimePlanGrouping("by-aspect", WITHOUT_LIFE_PLAN, yearly),
    ).toBe(TimePlanGrouping.MERGED);
  });
});
