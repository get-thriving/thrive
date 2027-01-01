import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { InitiativeProgressState } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { InitiativeMeasureRow } from "#/core/apps/initiatives/sub/measure/component/measure-row";
import {
  TODAY,
  aCheckEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

const show = (
  entry: InitiativeMeasureEntry,
  as?: Parameters<typeof InitiativeMeasureRow>[0]["as"],
) =>
  renderWithProviders(
    <InitiativeMeasureRow
      entry={entry}
      range={{ start: "2026-01-01", end: "2026-12-31" }}
      today={TODAY}
      as={as}
    />,
  );

it("says what is wanted and how it is going", async () => {
  show(aWeightEntry());

  expect(await screen.findByText("Weight")).toBeTruthy();
  expect(screen.getByTitle("Metric")).toBeTruthy();
  expect(
    screen.getByText("At most 85 by 1 Sep 2026, held 3 months"),
  ).toBeTruthy();
  expect(screen.getByText("88, from 95")).toBeTruthy();
  expect(screen.getByText("On track")).toBeTruthy();
  expect(
    screen.getByRole("progressbar", { name: "Weight: 88, from 95" }),
  ).toBeTruthy();
});

it("can show as what it is in, with its role there", async () => {
  show(aWeightEntry(), { icon: <b>!</b>, name: "Health", role: "Outcome" });

  expect(await screen.findByText("Health")).toBeTruthy();
  expect(screen.getByText("!")).toBeTruthy();
  expect(screen.queryByText("Weight")).toBeNull();
  expect(screen.getByText(/^Outcome: At most 85 by/u)).toBeTruthy();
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

  expect(await screen.findByText("88 since 1 Jun")).toBeTruthy();
  expect(screen.getByText(", to 1 Sep 2026")).toBeTruthy();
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
