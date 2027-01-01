import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeSubjectIcon } from "#/core/apps/initiatives/sub/measure/component/subject-icon";
import { INITIATIVE_SUBJECT_TAGS } from "#/core/apps/initiatives/sub/measure/subject";
import { renderWithProviders } from "#/core/testing/render";

it("has an icon of its own for every kind", async () => {
  renderWithProviders(
    <>
      {INITIATIVE_SUBJECT_TAGS.map((tag) => (
        <InitiativeSubjectIcon key={tag} tag={tag} titleAccess={tag} />
      ))}
    </>,
  );

  const icons = [];
  for (const tag of INITIATIVE_SUBJECT_TAGS) {
    icons.push((await screen.findByTitle(tag)).closest("svg")!.innerHTML);
  }
  expect(new Set(icons).size).toBe(INITIATIVE_SUBJECT_TAGS.length);
});
