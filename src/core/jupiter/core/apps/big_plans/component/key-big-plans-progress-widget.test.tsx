import type { ADate, EntityId, WidgetGeometry } from "@jupiter/webapi-client";
import { KeyBigPlansProgressHomeWidgetProperties } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { KeyBigPlansProgressWidget } from "#/core/apps/big_plans/component/key-big-plans-progress-widget";
import {
  aBigPlan,
  someBigPlanStats,
} from "#/core/apps/big_plans/testing/big-plan";
import type { WidgetProps } from "#/core/home/component/common";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const MOVE = aBigPlan("3", "Move house", {
  actionable_date: "2026-07-01" as ADate,
});
const DUTCH = aBigPlan("4", "Learn Dutch", {
  actionable_date: "2026-06-01" as ADate,
});

function show(extra: Partial<WidgetProps> = {}) {
  return renderWithProviders(
    <KeyBigPlansProgressWidget
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      settingsLocation="/app/workspace/home/settings/widgets/9"
      keyBigPlans={{
        bigPlans: [MOVE, DUTCH].map((bigPlan) => ({
          bigPlan,
          stats: someBigPlanStats(bigPlan.ref_id, 0, 0),
          milestones: [],
        })),
      }}
      {...extra}
    />,
  );
}

describe("KeyBigPlansProgressWidget", () => {
  it("shows the key big plans, the soonest first", async () => {
    show();

    expect(await screen.findByText("📋 Key Big Plans Progress")).toBeTruthy();
    expect(
      screen.getAllByRole("link").map((link) => link.getAttribute("href")),
    ).toEqual([
      "/app/workspace/apps/big-plans/4",
      "/app/workspace/apps/big-plans/3",
    ]);
  });

  it("shows only those it was set up for", async () => {
    show({
      properties: {
        kind: KeyBigPlansProgressHomeWidgetProperties.kind
          .KEY_BIG_PLANS_PROGRESS,
        big_plan_ref_ids: ["3" as EntityId],
      },
    });

    expect(await screen.findByText("Move house")).toBeTruthy();
    expect(screen.queryByText("Learn Dutch")).toBeNull();
  });

  it("asks to be set up when it has nothing to show", async () => {
    show({
      properties: {
        kind: KeyBigPlansProgressHomeWidgetProperties.kind
          .KEY_BIG_PLANS_PROGRESS,
        big_plan_ref_ids: [],
      },
    });

    expect(await screen.findByText("No Big Plans To Show")).toBeTruthy();
  });
});
