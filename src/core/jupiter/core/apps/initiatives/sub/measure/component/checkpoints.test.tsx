import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { InitiativeCheckpointState as State } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { InitiativeCheckpoints } from "#/core/apps/initiatives/sub/measure/component/checkpoints";
import {
  TODAY,
  aCheckpointProgress,
  aGymEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

function show(entry: InitiativeMeasureEntry, phone = false) {
  const Shell = phone ? OnAPhone : "div";
  return renderWithProviders(
    <Shell data-testid="shell">
      <InitiativeCheckpoints
        entry={entry}
        range={{ start: "2026-01-01", end: "2026-12-31" }}
        today={TODAY}
      />
      <p>after</p>
    </Shell>,
  );
}

const steps = async () =>
  within(await screen.findByRole("list", { name: "Checkpoints" }))
    .getAllByRole("listitem")
    .map((it) => it.textContent);

describe("InitiativeCheckpoints", () => {
  it("says how each went, and when it is held", async () => {
    show(aWeightEntry());

    expect(await steps()).toEqual([
      expect.stringMatching(/90 by 1 Mar89\.5 on 22 Feb$/u),
      expect.stringMatching(/85 by 1 SepNext, in 78 days$/u),
      "Hold to 1 DecStarts at 85",
    ]);
  });

  it("says that it is held now", async () => {
    show(aWeightEntry({ progress: { holding_until: "2026-10-05" } }));

    expect((await steps())[2]).toBe("Hold to 5 OctHolding now");
  });

  it("names the state of each", async () => {
    const states = Object.values(State);
    show(
      aGymEntry({
        progress: {
          checkpoints: states.map((state, index) =>
            aCheckpointProgress(50 + index, `2026-0${index + 1}-01`, state),
          ),
        },
      }),
    );

    for (const name of ["Reached", "Missed", "Skipped", "Next", "Later"]) {
      expect((await screen.findAllByTitle(name)).length).toBe(1);
    }
  });

  it("is not there for only one, or for what can't be seen", async () => {
    const { rerender } = show(aGymEntry());
    await screen.findByText("after");
    expect(screen.queryByRole("list")).toBeNull();

    rerender(
      <InitiativeCheckpoints
        entry={{ ...aGymEntry(), progress: null }}
        range={{ start: "2026-01-01", end: "2026-12-31" }}
        today={TODAY}
      />,
    );
    expect(screen.queryByRole("list")).toBeNull();
  });

  it("has only the next one on a phone, until asked for the rest", async () => {
    const { user } = show(aWeightEntry(), true);

    expect(await steps()).toHaveLength(1);
    expect((await steps())[0]).toMatch("85 by 1 Sep");

    await user.click(screen.getByRole("button", { name: "All 2" }));
    expect(await steps()).toHaveLength(3);
    await user.click(screen.getByRole("button", { name: "Only the next one" }));
    expect(await steps()).toHaveLength(1);
  });

  it("has the last one on a phone when none is next", async () => {
    show(
      aGymEntry({
        progress: {
          checkpoints: [
            aCheckpointProgress(50, "2026-03-01", State.REACHED),
            aCheckpointProgress(90, "2026-06-01", State.MISSED),
          ],
        },
      }),
      true,
    );

    expect((await steps())[0]).toMatch("90% by 1 Jun");
  });
});
