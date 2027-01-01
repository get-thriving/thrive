import {
  InitiativeProgressState as State,
  InitiativeStatus,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  countInitiativeStates,
  initiativeStanding,
} from "#/core/apps/initiatives/standing";
import { aGymEntry } from "#/core/apps/initiatives/testing/initiative";

const inStates = (...states: State[]) =>
  states.map((state) => aGymEntry({ progress: { state } }));

it("counts how many are in each state, without those that can't be seen", () => {
  const counts = countInitiativeStates([
    ...inStates(State.BEHIND, State.BEHIND, State.REACHED),
    { ...aGymEntry(), progress: null },
  ]);
  expect(counts).toMatchObject({
    [State.BEHIND]: 2,
    [State.REACHED]: 1,
    [State.MISSED]: 0,
  });
});

describe("initiativeStanding", () => {
  it.each([
    [[State.MISSED, State.BEHIND, State.REACHED], "1 missed, 1 behind", "bad"],
    [[State.MISSED, State.ON_TRACK], "1 missed", "bad"],
    [[State.BEHIND, State.BEHIND, State.ON_TRACK], "2 behind", "warning"],
    [[State.ON_TRACK, State.NO_DATA], "On track", "good"],
    [[State.REACHED, State.HOLDING], "On track", "good"],
    [[State.REACHED, State.REACHED], "All reached", "done"],
    [[State.NO_DATA, State.NOT_STARTED], "No data yet", "neutral"],
    [[], "No targets", "neutral"],
  ])("of one in progress with %o is %s", (states, text, tone) => {
    expect(
      initiativeStanding(
        { status: InitiativeStatus.IN_PROGRESS },
        inStates(...states),
      ),
    ).toEqual({ text, tone });
  });

  it("is the status of one that is not in progress", () => {
    const measures = inStates(State.REACHED, State.MISSED);
    expect(
      initiativeStanding({ status: InitiativeStatus.NOT_STARTED }, measures),
    ).toEqual({ text: "Not started", tone: "neutral" });
    expect(
      initiativeStanding({ status: InitiativeStatus.FINISHED }, measures),
    ).toEqual({ text: "Finished, 1 of 2", tone: "done" });
    expect(
      initiativeStanding({ status: InitiativeStatus.FINISHED }, []),
    ).toEqual({ text: "Finished", tone: "done" });
  });
});
