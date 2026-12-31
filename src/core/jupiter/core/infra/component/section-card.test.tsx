import { screen } from "@testing-library/react";
import { useContext } from "react";
import { describe, expect, it } from "vitest";

import { StrataColumnKeyContext } from "#/core/infra/component/layout/strata-column-key-context";
import { StrataHeaderSlotOutlet } from "#/core/infra/component/layout/strata-header-slot-outlet";
import {
  ActionsPosition,
  SectionCard,
} from "#/core/infra/component/section-card";
import { StrataSectionFormContext } from "#/core/infra/component/strata-section-form-context";
import { StrataHeaderLendContext } from "#/core/infra/component/strata-header-lend-context";
import { renderWithProviders } from "#/core/testing/render";

function Save() {
  const form = useContext(StrataSectionFormContext);
  return (
    <button type="submit" form={form ?? undefined}>
      Save
    </button>
  );
}

describe("SectionCard", () => {
  it("is a form with a header, its body and its actions", async () => {
    renderWithProviders(
      <SectionCard
        id="props"
        title="Properties"
        formId="props-form"
        actions={<Save />}
      >
        <input name="name" aria-label="Name" />
      </SectionCard>,
    );

    const form = (await screen.findByLabelText("Name")).closest("form")!;
    expect(form.id).toBe("props-form");
    expect(form.getAttribute("method")).toBe("post");
    expect(screen.getByText("Properties")).toBeTruthy();
    expect(form.contains(screen.getByRole("button", { name: "Save" }))).toBe(
      true,
    );
  });

  it("draws its actions below the body when asked", async () => {
    renderWithProviders(
      <SectionCard
        title="Properties"
        actionsPosition={ActionsPosition.BELOW}
        actions={<Save />}
        method="get"
      >
        <p>body</p>
      </SectionCard>,
    );

    const body = await screen.findByText("body");
    const save = screen.getByRole("button", { name: "Save" });
    expect(
      body.compareDocumentPosition(save) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(save.closest("form")?.getAttribute("method")).toBe("get");
  });

  it("lends its title and actions to the header of the column, as the first card", async () => {
    renderWithProviders(
      <StrataColumnKeyContext.Provider value="habit">
        <header data-testid="column-header">
          <StrataHeaderSlotOutlet columnKey="habit" />
        </header>
        <StrataHeaderLendContext.Provider value>
          <SectionCard
            title="Properties"
            formId="props-form"
            actions={<Save />}
          >
            <p>body</p>
          </SectionCard>
        </StrataHeaderLendContext.Provider>
      </StrataColumnKeyContext.Provider>,
    );

    const save = await screen.findByRole("button", { name: "Save" });
    expect(save.closest("[data-testid='column-header']")).not.toBeNull();
    expect(save.getAttribute("form")).toBe("props-form");
    expect(screen.queryByText("Properties")).toBeNull();
  });
});
