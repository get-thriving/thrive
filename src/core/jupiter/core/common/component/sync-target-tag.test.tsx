import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SyncTarget } from "@jupiter/webapi-client";

import { SyncTargetTag } from "#/core/common/component/sync-target-tag";
import { renderWithProviders } from "#/core/testing/render";

describe("SyncTargetTag", () => {
  it("names what generated the task", async () => {
    renderWithProviders(<SyncTargetTag target={SyncTarget.LIFE_PLAN_EVAL} />);

    expect(await screen.findByText("Life Plan Eval")).toBeTruthy();
  });
});
