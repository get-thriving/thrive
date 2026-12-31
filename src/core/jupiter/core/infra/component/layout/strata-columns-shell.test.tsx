import { screen } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { StrataColumnsContext } from "#/core/infra/component/layout/strata-columns-context";
import { StrataColumnsShell } from "#/core/infra/component/layout/strata-columns-shell";
import { renderWithProviders } from "#/core/testing/render";

function Reads() {
  const api = useContext(StrataColumnsContext);
  return (
    <p>{api === null ? "none" : `from ${api.offsetLeft} phone ${api.phone}`}</p>
  );
}

describe("StrataColumnsShell", () => {
  it("gives the workspace the columns", async () => {
    renderWithProviders(
      <StrataColumnsShell offsetLeft={64} phone={false}>
        <Reads />
      </StrataColumnsShell>,
    );

    expect(await screen.findByText("from 64 phone false")).toBeTruthy();
  });
});
