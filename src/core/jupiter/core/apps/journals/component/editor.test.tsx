import type { Tag, UserLight } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { JournalEditor } from "#/core/apps/journals/component/editor";
import { aJournal } from "#/core/apps/journals/testing/journal";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const HEALTH = { ref_id: "9", name: "Health" } as Tag;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(
  corePropertyEditable: boolean,
  inputsEnabled = true,
  entityOwner?: UserLight,
) {
  return renderWithProviders(
    <JournalEditor
      journal={aJournal("1")}
      tags={[HEALTH]}
      allTags={[HEALTH]}
      inputsEnabled={inputsEnabled}
      corePropertyEditable={corePropertyEditable}
      topLevelInfo={makeTopLevelInfo()}
      entityOwner={entityOwner}
      actionResult={aFieldError("/period", "Pick a period")}
    />,
  );
}

describe("JournalEditor", () => {
  it("changes the date and period of a journal one may change", async () => {
    show(true);

    expect(await screen.findByText("Pick a period")).toBeTruthy();
    expect(input("rightNow").value).toBe("2026-06-15");
    expect(input("rightNow")).toBeEnabled();
    expect(input("period").value).toBe(RecurringTaskPeriod.WEEKLY);
    expect(input("tags").value).toBe("Health");
    expect(
      screen.getByRole("button", { name: "Change Time Config" }),
    ).toBeEnabled();
    expect(screen.getByRole("button", { name: "Refresh Stats" })).toBeEnabled();
  });

  it("keeps the date and period of a generated journal", async () => {
    show(false);

    await screen.findByText("Properties");
    expect(input("rightNow")).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Change Time Config" }),
    ).toBeDisabled();
    expect(screen.getByRole("button", { name: "Refresh Stats" })).toBeEnabled();
  });

  it("changes nothing when inputs are off", async () => {
    show(true, false);

    await screen.findByText("Properties");
    expect(input("rightNow")).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Refresh Stats" }),
    ).toBeDisabled();
  });
});
