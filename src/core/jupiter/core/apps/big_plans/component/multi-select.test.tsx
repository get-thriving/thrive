import type { EntityId } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it, vi } from "vitest";

import { BigPlanMultiSelect } from "#/core/apps/big_plans/component/multi-select";
import {
  aBigPlan,
  aBigPlanSummary,
} from "#/core/apps/big_plans/testing/big-plan";
import { renderWithProviders } from "#/core/testing/render";

const PLANS = [
  aBigPlanSummary(aBigPlan("3", "Move house")),
  aBigPlanSummary(aBigPlan("4", "Learn Dutch")),
  aBigPlanSummary(aBigPlan("5", "Build a shed")),
];

function show(props: Partial<ComponentProps<typeof BigPlanMultiSelect>> = {}) {
  return renderWithProviders(
    <BigPlanMultiSelect
      name="plans"
      label="Depends On"
      inputsEnabled
      disabled={false}
      allBigPlans={PLANS}
      {...props}
    />,
  );
}

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='plans']")!.value;
}

describe("BigPlanMultiSelect", () => {
  it("offers the other big plans by name, and adds them", async () => {
    const onChange = vi.fn();
    const { user } = show({ exceptRefId: "4" as EntityId, onChange });

    await user.click(
      await screen.findByRole("combobox", { name: "Depends On" }),
    );
    expect(
      (await screen.findAllByRole("option")).map(
        (option) => option.textContent,
      ),
    ).toEqual(["Build a shed", "Move house"]);
    await user.click(screen.getByRole("option", { name: "Move house" }));

    expect(picked()).toBe("3");
    expect(onChange).toHaveBeenCalledWith(["3"]);
  });

  it("keeps a big plan it can't name", async () => {
    show({ defaultValue: ["3", "9"] as EntityId[] });

    expect(await screen.findByText("Big Plan #9")).toBeTruthy();
    expect(picked()).toBe("3,9");
  });

  it("lets no more than the most be picked", async () => {
    const { user } = show({
      defaultValue: ["3"] as EntityId[],
      maxSelections: 1,
    });

    expect(await screen.findByText("Select up to 1.")).toBeTruthy();
    await user.click(screen.getByRole("combobox", { name: "Depends On" }));
    expect(screen.getByRole("option", { name: "Learn Dutch" })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
  });

  it("is shut when there is nothing to pick", async () => {
    show({ allBigPlans: [] });

    expect(
      await screen.findByRole("combobox", { name: "Depends On" }),
    ).toBeDisabled();
  });
});
