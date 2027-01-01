import { InitiativeStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { InitiativeStatusSelect } from "#/core/apps/initiatives/component/status-select";
import { renderWithProviders } from "#/core/testing/render";

it("picks another status, and never none", async () => {
  const onChange = vi.fn();
  const { user } = renderWithProviders(
    <InitiativeStatusSelect
      value={InitiativeStatus.NOT_STARTED}
      inputsEnabled={true}
      onChange={onChange}
    />,
  );

  const now = await screen.findByRole("button", { name: "Not started" });
  expect(now).toHaveAttribute("aria-pressed", "true");
  await user.click(now);
  expect(onChange).not.toHaveBeenCalled();

  await user.click(screen.getByRole("button", { name: "Finished" }));
  expect(onChange).toHaveBeenCalledExactlyOnceWith(InitiativeStatus.FINISHED);
});
