import type { InitiativeMeasure } from "@jupiter/webapi-client";
import { InitiativeStatus, NamedEntityTag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativePicker } from "#/core/apps/initiatives/component/picker";
import {
  aGymEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

const SUBJECT = { tag: NamedEntityTag.HABIT, refId: "22" } as const;

const show = (names: string[], measures: InitiativeMeasure[] = []) =>
  renderWithProviders(
    <InitiativePicker
      subject={SUBJECT}
      entries={names.map((name, index) =>
        anInitiativeFound(
          anInitiative(`${index + 1}`, name, {
            status:
              name === "Done"
                ? InitiativeStatus.FINISHED
                : InitiativeStatus.IN_PROGRESS,
          }),
        ),
      )}
      measures={measures}
    />,
  );

it("leads from an initiative to setting the target there", async () => {
  show(["Health", "Done"]);

  const health = await screen.findByRole("link", { name: /Health/u });
  expect(health).toHaveTextContent("In progress, Jan to Dec 2026");
  expect(health).toHaveAttribute(
    "href",
    "/app/workspace/apps/initiatives/1/measures/new?subject=Habit%3Astd%3A22",
  );
  expect(screen.queryByText("Done")).toBeNull();
});

it("does not offer one it is in already", async () => {
  show(["Health"], [aGymEntry().measure]);

  const health = await screen.findByRole("link", { name: /Health/u });
  expect(health).toHaveTextContent("Already an effort here");
  expect(health).toHaveAttribute("aria-disabled", "true");
});

it("goes to make one, for when there is none", async () => {
  show([]);

  expect(
    await screen.findByText(
      "There is no initiative under way to add this habit to.",
    ),
  ).toBeTruthy();
  expect(screen.getByRole("link", { name: "New initiative" })).toHaveAttribute(
    "href",
    "/app/workspace/apps/initiatives/new?subject=Habit%3Astd%3A22",
  );
});
