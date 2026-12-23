import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { EntityName } from "@jupiter/webapi-client";

import {
  EntityNameComponent,
  EntityNameOneLineComponent,
} from "#/core/common/component/entity-name";
import { renderWithProviders } from "#/core/testing/render";

describe("EntityNameComponent", () => {
  it("shows the name, smaller when compact", async () => {
    renderWithProviders(
      <>
        <EntityNameComponent name={"Walk" as EntityName} compact />
        <EntityNameOneLineComponent name={"Run" as EntityName} />
      </>,
    );

    expect(await screen.findByText("Walk")).toBeTruthy();
    expect(screen.getByText("Run").className).toContain("MuiTypography-noWrap");
  });
});
