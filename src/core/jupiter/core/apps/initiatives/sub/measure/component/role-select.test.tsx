import { InitiativeMeasureRole } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { InitiativeMeasureRoleSelect } from "#/core/apps/initiatives/sub/measure/component/role-select";
import { renderWithProviders } from "#/core/testing/render";

it("picks the other role, and never none", async () => {
  const onChange = vi.fn();
  const { user } = renderWithProviders(
    <InitiativeMeasureRoleSelect
      value={InitiativeMeasureRole.EFFORT}
      inputsEnabled={true}
      onChange={onChange}
    />,
  );

  await user.click(await screen.findByRole("button", { name: "Effort" }));
  expect(onChange).not.toHaveBeenCalled();
  await user.click(screen.getByRole("button", { name: "Outcome" }));
  expect(onChange).toHaveBeenCalledExactlyOnceWith(
    InitiativeMeasureRole.OUTCOME,
  );
});
