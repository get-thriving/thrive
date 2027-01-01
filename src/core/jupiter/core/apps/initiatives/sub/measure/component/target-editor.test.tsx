import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { InitiativeTargetSide } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { InitiativeTargetEditor } from "#/core/apps/initiatives/sub/measure/component/target-editor";
import { measureEntryFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import type { InitiativeTargetDraft } from "#/core/apps/initiatives/sub/measure/target-draft";
import { targetToDraft } from "#/core/apps/initiatives/sub/measure/target-draft";
import {
  TODAY,
  aCheckEntry,
  aGymEntry,
  aMealsEntry,
  aPlaysEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

const YEAR = { start: "2026-01-01", end: "2026-12-31" };

function show(entry: InitiativeMeasureEntry, inputsEnabled = true) {
  const onChange = vi.fn();
  function Edited() {
    const [draft, setDraft] = useState(() =>
      targetToDraft(entry.measure.target, YEAR),
    );
    return (
      <InitiativeTargetEditor
        facts={measureEntryFacts(entry)!}
        range={YEAR}
        today={TODAY}
        value={draft}
        inputsEnabled={inputsEnabled}
        onChange={(next, isTyping) => {
          onChange(next, isTyping);
          setDraft(next);
        }}
      />
    );
  }
  const last = () =>
    onChange.mock.lastCall as [InitiativeTargetDraft, boolean] | undefined;
  return { ...renderWithProviders(<Edited />), last };
}

describe("InitiativeTargetEditor", () => {
  it("sets the side, the checkpoints and the hold of a metric", async () => {
    const { user, last } = show(aWeightEntry());

    await user.click(await screen.findByRole("button", { name: "At least" }));
    expect(last()).toEqual([
      expect.objectContaining({ side: InitiativeTargetSide.AT_LEAST }),
      false,
    ]);
    // The side there is can't be taken away.
    await user.click(screen.getByRole("button", { name: "At least" }));
    expect(last()![0].side).toBe(InitiativeTargetSide.AT_LEAST);

    fireEvent.change(screen.getByLabelText("Value 2"), {
      target: { value: "84.5" },
    });
    expect(last()![0].checkpoints[1].value).toBe("84.5");
    expect(last()![1]).toBe(true);

    expect(screen.getByText("to 1 Dec 2026")).toBeTruthy();
    const hold = screen.getByLabelText("Then hold for");
    fireEvent.change(hold, { target: { value: "2" } });
    expect(last()).toEqual([
      expect.objectContaining({ holdForMonths: "2" }),
      true,
    ]);
    expect(screen.getByText("to 1 Nov 2026")).toBeTruthy();
    fireEvent.change(hold, { target: { value: "0" } });
    expect(last()![0].holdForMonths).toBe("");
    expect(screen.queryByText(/^to /u)).toBeNull();
  });

  it("adds a checkpoint and takes one out", async () => {
    const { user, last } = show(aGymEntry());

    expect(
      screen.queryByRole("button", { name: "Remove checkpoint 1" }),
    ).toBeNull();
    await user.click(
      await screen.findByRole("button", { name: "Add checkpoint" }),
    );
    expect(last()![0].checkpoints).toHaveLength(2);
    expect(last()![1]).toBe(false);

    await user.click(
      screen.getByRole("button", { name: "Remove checkpoint 1" }),
    );
    expect(last()![0].checkpoints).toEqual([
      { value: "90", date: "2026-12-31" },
    ]);
  });

  it("sets a date, and none while it is being typed", async () => {
    const { last } = show(aPlaysEntry());
    await screen.findByLabelText("Value 1");
    const date = document.querySelector<HTMLInputElement>(
      "input[name='checkpointDate0']",
    )!;

    fireEvent.change(date, { target: { value: "2026-07-31" } });
    expect(last()![0].checkpoints[0].date).toBe("2026-07-31");
    fireEvent.change(date, { target: { value: "" } });
    expect(last()![0].checkpoints[0].date).toBe("");
    expect(
      await screen.findByRole("button", { name: "Add checkpoint" }),
    ).toBeDisabled();
  });

  it("measures a habit by the share or by the number of times", async () => {
    const { user, last } = show(aGymEntry());

    expect(
      (await screen.findByLabelText("Value 1")).parentElement,
    ).toHaveTextContent("%");
    await user.click(screen.getByRole("button", { name: "Number of times" }));
    expect(last()![0]).toMatchObject({
      kind: "times",
      checkpoints: [{ value: "140", date: "2026-12-31" }],
    });
    expect(screen.getByLabelText("Value 1").parentElement).toHaveTextContent(
      "times",
    );
  });

  it("has only a date for a big plan", async () => {
    show(aCheckEntry());

    expect(await screen.findByLabelText("Done by")).toHaveValue("2026-06-30");
    expect(screen.queryByLabelText("Value 1")).toBeNull();
    expect(screen.queryByRole("button", { name: "Add checkpoint" })).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("warns of more times than it comes up", async () => {
    show(aMealsEntry());

    const value = await screen.findByLabelText("Value 1");
    expect(screen.getByRole("alert")).toHaveTextContent("It adds up from");
    fireEvent.change(value, { target: { value: "99" } });
    expect(screen.getByRole("alert")).toHaveTextContent(
      "it comes up only about 52 times",
    );
  });

  it("can't be changed when it is not to be", async () => {
    show(aWeightEntry(), false);

    expect(await screen.findByLabelText("Value 1")).toBeDisabled();
    for (const button of ["At most", "Add checkpoint", "Remove checkpoint 1"]) {
      expect(screen.getByRole("button", { name: button })).toBeDisabled();
    }
  });
});
