import { BigPlanStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BigPlanStatusBigTag } from "#/core/apps/big_plans/component/status-big-tag";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

describe("BigPlanStatusBigTag", () => {
  it("names the status on a big screen, and shows its icon on a phone", async () => {
    renderWithProviders(
      <>
        <BigPlanStatusBigTag status={BigPlanStatus.IN_PROGRESS} />
        <OnAPhone>
          <BigPlanStatusBigTag status={BigPlanStatus.IN_PROGRESS} />
        </OnAPhone>
      </>,
    );

    expect(await screen.findByText("In Progress")).toBeTruthy();
    expect(screen.getByText("🚧")).toBeTruthy();
  });
});
