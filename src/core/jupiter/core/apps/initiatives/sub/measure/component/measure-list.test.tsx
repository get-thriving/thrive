import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeMeasureList } from "#/core/apps/initiatives/sub/measure/component/measure-list";
import {
  TODAY,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

it("leads from each to its target, with its checkpoints", async () => {
  renderWithProviders(
    <InitiativeMeasureList
      initiativeRefId="1"
      range={{ start: "2026-01-01", end: "2026-12-31" }}
      entries={[aWeightEntry()]}
      today={TODAY}
    />,
  );

  expect(await screen.findByRole("link", { name: /Weight/u })).toHaveAttribute(
    "href",
    "/app/workspace/apps/initiatives/1/measures/11",
  );
  expect(screen.getByRole("list", { name: "Checkpoints" })).toBeTruthy();
});

it("leaves the checkpoints out where there is no room", async () => {
  renderWithProviders(
    <InitiativeMeasureList
      initiativeRefId="1"
      range={{ start: "2026-01-01", end: "2026-12-31" }}
      entries={[aWeightEntry()]}
      today={TODAY}
      withoutCheckpoints
    />,
  );

  expect(await screen.findByRole("link", { name: /Weight/u })).toBeTruthy();
  expect(screen.queryByRole("list", { name: "Checkpoints" })).toBeNull();
});
