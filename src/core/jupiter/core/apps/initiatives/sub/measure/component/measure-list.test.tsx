import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { InitiativeProgressState } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { InitiativeMeasureList } from "#/core/apps/initiatives/sub/measure/component/measure-list";
import {
  TODAY,
  aCheckEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

const show = (...entries: InitiativeMeasureEntry[]) =>
  renderWithProviders(
    <InitiativeMeasureList
      initiativeRefId="1"
      range={{ start: "2026-01-01", end: "2026-12-31" }}
      entries={entries}
      today={TODAY}
    />,
  );

it("says what is wanted, how it is going, and leads to its target", async () => {
  show(aWeightEntry());

  const row = await screen.findByRole("link", { name: /Weight/u });
  expect(row).toHaveAttribute(
    "href",
    "/app/workspace/apps/initiatives/1/measures/11",
  );
  expect(row).toHaveTextContent("At most 85 by 1 Sep 2026, held 3 months");
  expect(row).toHaveTextContent("88, from 95");
  expect(row).toHaveTextContent("On track");
  expect(
    screen.getByRole("progressbar", { name: "Weight: 88, from 95" }),
  ).toBeTruthy();
  expect(screen.getByRole("list", { name: "Checkpoints" })).toBeTruthy();
});

it("says until when it is held", async () => {
  show(
    aWeightEntry({
      progress: {
        state: InitiativeProgressState.HOLDING,
        holding_since: "2026-06-01",
        holding_until: "2026-09-01",
      },
    }),
  );

  expect(await screen.findByRole("link")).toHaveTextContent(
    "88 since 1 Jun, to 1 Sep 2026",
  );
});

it("warns of a big plan that is due later than its target", async () => {
  show({
    ...aCheckEntry(),
    big_plan: aBigPlan("24", "Medical check", { due_date: "2026-08-01" }),
  });

  expect(
    await screen.findByText(/The big plan itself is due on 1 Aug 2026/u),
  ).toBeTruthy();
});

it("says so of what can't be seen any more", async () => {
  show({ ...aCheckEntry(), big_plan: null, progress: null });

  expect(
    await screen.findByText("A big plan you can no longer see"),
  ).toBeTruthy();
  expect(screen.queryByRole("progressbar")).toBeNull();
});
