import { InitiativeMeasureRole, NamedEntityTag } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { SubjectToPick } from "#/core/apps/initiatives/sub/measure/component/subject-picker";
import { InitiativeSubjectPicker } from "#/core/apps/initiatives/sub/measure/component/subject-picker";
import { aGymEntry } from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

const SUBJECTS: SubjectToPick[] = [
  { tag: NamedEntityTag.METRIC, refId: "21", name: "Weight" },
  {
    tag: NamedEntityTag.HABIT,
    refId: "22",
    name: "Go to the gym",
    detail: "weekly",
  },
  {
    tag: NamedEntityTag.HABIT,
    refId: "26",
    name: "Weigh the food",
    detail: "daily",
  },
];

function show(subjects = SUBJECTS) {
  return renderWithProviders(
    <InitiativeSubjectPicker
      initiativeRefId="1"
      role={InitiativeMeasureRole.EFFORT}
      tags={[NamedEntityTag.METRIC, NamedEntityTag.HABIT]}
      subjects={subjects}
      measures={[aGymEntry().measure]}
    />,
  );
}

const found = async () =>
  within(await screen.findByRole("list", { name: "Found" }))
    .queryAllByRole("link")
    .map((it) => it.textContent);

describe("InitiativeSubjectPicker", () => {
  it("is ready to type in, and finds by name and by kind", async () => {
    const { user } = show();

    expect(await screen.findByLabelText("Find by name")).toHaveFocus();
    expect(await found()).toEqual([
      "WeightMetric",
      "Go to the gymAlready an effort here",
      "Weigh the foodHabit, daily",
    ]);

    await user.keyboard(" weig");
    expect(await found()).toEqual([
      "WeightMetric",
      "Weigh the foodHabit, daily",
    ]);
    await user.click(screen.getByRole("button", { name: "Habits" }));
    expect(await found()).toEqual(["Weigh the foodHabit, daily"]);
    await user.keyboard("{Tab}");
    await user.type(screen.getByLabelText("Find by name"), "zzz");
    expect(await found()).toEqual([]);
    expect(screen.getByText("Nothing by that name.")).toBeTruthy();
  });

  it("leads to the target of what is picked, for the role asked for", async () => {
    show();

    expect(
      await screen.findByRole("link", { name: /^Weight/u }),
    ).toHaveAttribute(
      "href",
      "/app/workspace/apps/initiatives/1/measures/new?role=effort&subject=Metric%3Astd%3A21",
    );
    expect(screen.getByRole("link", { name: /gym/u })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
  });

  it("leads to make a new one, of the kind that is looked at", async () => {
    const { user } = show();
    const makes = () =>
      within(screen.getByRole("group", { name: "Make a new one" }))
        .getAllByRole("link")
        .map((it) => it.textContent);

    expect(
      await screen.findByRole("link", { name: "New metric" }),
    ).toHaveAttribute(
      "href",
      "/app/workspace/apps/metrics/new?forInitiative=1&initiativeRole=effort",
    );
    expect(makes()).toEqual(["New metric", "New habit"]);
    await user.click(screen.getByRole("button", { name: "Habits" }));
    expect(makes()).toEqual(["New habit"]);
  });

  it("shows only the first of very many", async () => {
    show(
      Array.from({ length: 53 }, (_, index) => ({
        tag: NamedEntityTag.METRIC,
        refId: String(index),
        name: `Metric ${index}`,
      })),
    );

    expect(await found()).toHaveLength(50);
    expect(
      screen.getByText("And 3 more. Type a name to find them."),
    ).toBeTruthy();
  });
});
