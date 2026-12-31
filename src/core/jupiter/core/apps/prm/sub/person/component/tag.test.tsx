import type { Contact } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PersonTag } from "#/core/apps/prm/sub/person/component/tag";
import { aPerson } from "#/core/apps/prm/testing/prm";
import { renderWithProviders } from "#/core/testing/render";

describe("PersonTag", () => {
  it("names the person by their contact", async () => {
    renderWithProviders(
      <PersonTag
        person={aPerson("3")}
        contact={{ ref_id: "5", name: "Grace" } as Contact}
      />,
    );

    expect(await screen.findByText("Grace")).toBeTruthy();
  });
});
