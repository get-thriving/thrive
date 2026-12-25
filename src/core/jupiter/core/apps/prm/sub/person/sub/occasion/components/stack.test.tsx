import type { Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { OccasionStack } from "#/core/apps/prm/sub/person/sub/occasion/components/stack";
import { anOccasion } from "#/core/apps/prm/testing/prm";
import { renderWithProviders } from "#/core/testing/render";

const OCCASIONS = [anOccasion("1", "12 Nov"), anOccasion("2", "3 Feb")];

describe("OccasionStack", () => {
  it("lists the occasions through the year, each a link to it", async () => {
    renderWithProviders(
      <OccasionStack
        occasions={OCCASIONS}
        occasionTagsByRefId={{ "1": [{ ref_id: "9", name: "Gift" } as Tag] }}
      />,
    );

    const links = await screen.findAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/app/workspace/apps/prm/persons/3/occasions/2",
      "/app/workspace/apps/prm/persons/3/occasions/1",
    ]);
    expect(links[0].textContent).toContain("is on 3 Feb");
    expect(links[1].textContent).toContain("#Gift");
  });

  it("links nowhere when links are off", async () => {
    renderWithProviders(
      <OccasionStack
        occasions={OCCASIONS}
        occasionTagsByRefId={{}}
        linksEnabled={false}
      />,
    );

    expect(await screen.findByText("Occasion 1")).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });
});
