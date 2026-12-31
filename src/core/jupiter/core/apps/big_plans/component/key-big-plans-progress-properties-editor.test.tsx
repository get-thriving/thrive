import type { EntityId } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { KeyBigPlansProgressPropertiesEditor } from "#/core/apps/big_plans/component/key-big-plans-progress-properties-editor";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { renderWithProviders } from "#/core/testing/render";

const MOVE = aBigPlan("3", "Move house");
const DUTCH = aBigPlan("4", "Learn Dutch");

function picked(): string {
  return document.querySelector<HTMLInputElement>("input[name='plans']")!.value;
}

describe("KeyBigPlansProgressPropertiesEditor", () => {
  it("lists the big plans included, and removes them", async () => {
    const { user } = renderWithProviders(
      <KeyBigPlansProgressPropertiesEditor
        name="plans"
        allBigPlans={[MOVE, DUTCH]}
        defaultValue={["3", "4"] as EntityId[]}
        inputsEnabled
      />,
    );

    expect(
      await screen.findByRole("button", { name: "Remove Move house" }),
    ).toBeTruthy();
    expect(picked()).toBe("3,4");
    expect(screen.queryByRole("button", { name: /^Move .* up$/u })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Remove Move house" }));

    expect(picked()).toBe("4");
  });

  it("says how many big plans it included are gone", async () => {
    renderWithProviders(
      <KeyBigPlansProgressPropertiesEditor
        name="plans"
        allBigPlans={[MOVE]}
        defaultValue={["3", "8", "9"] as EntityId[]}
        inputsEnabled
      />,
    );

    expect(
      await screen.findByText(/2 big plans this widget included are archived/u),
    ).toBeTruthy();
    expect(picked()).toBe("3");
  });
});
