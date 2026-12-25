import type { Contact, Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { VacationEditor } from "#/core/apps/vacations/sub/vacation/component/editor";
import { aVacation } from "#/core/apps/vacations/testing/vacation";
import { HOME } from "#/core/common/sub/locations/testing/location-routes";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const HEALTH = { ref_id: "9", name: "Health" } as Tag;
const GRACE = { ref_id: "5", name: "Grace" } as Contact;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(inputsEnabled: boolean) {
  return renderWithProviders(
    <VacationEditor
      vacation={aVacation("3")}
      tags={[HEALTH]}
      contacts={[GRACE]}
      locations={[HOME]}
      allTags={[HEALTH]}
      allContacts={[GRACE]}
      inputsEnabled={inputsEnabled}
      topLevelInfo={makeTopLevelInfo()}
      actionResult={aFieldError("/end_date", "Ends before it starts")}
    />,
  );
}

describe("VacationEditor", () => {
  it("edits a vacation's name, days, and what it is linked to", async () => {
    show(true);

    expect(await screen.findByText("Ends before it starts")).toBeTruthy();
    expect(input("name").value).toBe("By the sea");
    expect(input("startDate").value).toBe("2026-07-01");
    expect(input("endDate").value).toBe("2026-07-08");
    expect(input("tags").value).toBe("Health");
    expect(input("contacts_names").value).toBe("Grace");
    expect(input("locations").value).toBe("1");
    expect(screen.getByRole("button", { name: "Save" })).toBeEnabled();
  });

  it("changes nothing when inputs are off", async () => {
    show(false);

    await screen.findByText("Properties");
    expect(input("name")).toBeDisabled();
    expect(input("startDate")).toBeDisabled();
    expect(input("endDate")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  });
});
