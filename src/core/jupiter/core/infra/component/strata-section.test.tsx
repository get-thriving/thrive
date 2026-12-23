import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StrataColumnKeyContext } from "#/core/infra/component/layout/strata-column-key-context";
import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { StrataCommandsContext } from "#/core/infra/component/layout/strata-commands-context";
import { StrataCommandsRegistry } from "#/core/infra/component/layout/strata-commands-registry";
import { StrataSection } from "#/core/infra/component/strata-section";
import { StrataSectionStack } from "#/core/infra/component/strata-section-stack";
import { strataSplitKey } from "#/core/infra/strata/strata-columns-with-splits";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";
import { renderWithProviders } from "#/core/testing/render";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));

function columnsApi(overrides: Partial<StrataColumnsApi> = {}) {
  return {
    splits: [],
    registerSplit: vi.fn(() => () => {}),
    splitHost: () => null,
    focusColumn: vi.fn(),
    ...overrides,
  } as unknown as StrataColumnsApi;
}

function inStack(ui: React.ReactNode, api = columnsApi()) {
  return (
    <StrataColumnsContext.Provider value={api}>
      <StrataColumnKeyContext.Provider value="habit">
        <StrataSectionStack panelId="habit">{ui}</StrataSectionStack>
      </StrataColumnKeyContext.Provider>
    </StrataColumnsContext.Provider>
  );
}

describe("StrataSection", () => {
  it("is a form of its own, with a title, actions and a body", async () => {
    renderWithProviders(
      <StrataSection
        id="details"
        title="Details"
        summary="3 fields"
        actions={<button type="submit">Save</button>}
      >
        <input name="name" aria-label="Name" />
      </StrataSection>,
    );

    expect(await screen.findByText("Details")).toBeTruthy();
    expect(screen.getByText("3 fields")).toBeTruthy();
    const form = document.getElementById("details-form")!;
    expect(form.tagName).toBe("FORM");
    expect(form.getAttribute("method")).toBe("post");
    expect(form).toContainElement(screen.getByLabelText("Name"));
    expect(form).toContainElement(screen.getByRole("button", { name: "Save" }));
  });

  it("is no form when bare", async () => {
    renderWithProviders(
      <StrataSection id="details" title="Details" bare>
        Body
      </StrataSection>,
    );

    await screen.findByText("Body");
    expect(document.querySelector("form")).toBeNull();
  });

  it("collapses in a stack, and draws a lazy body only once it is opened", async () => {
    const { user } = renderWithProviders(
      inStack(
        <StrataSection id="notes" title="Notes" startsCollapsed lazy>
          The notes
        </StrataSection>,
      ),
    );

    const toggle = await screen.findByRole("button", { name: "Expand Notes" });
    expect(screen.queryByText("The notes")).toBeNull();
    expect(document.getElementById("notes")).toHaveAttribute(
      "data-strata-section-starts-collapsed",
      "true",
    );

    await user.click(toggle);
    expect(await screen.findByText("The notes")).toBeVisible();
    await user.click(screen.getByRole("button", { name: "Collapse Notes" }));
    // Drawn once, it stays, hidden.
    expect(screen.getByText("The notes")).not.toBeVisible();
  });

  it("can be split out when it has items, and says so to the columns", async () => {
    const api = columnsApi();
    const { user } = renderWithProviders(
      inStack(
        <StrataSection id="notes" title="Notes" items={2} split={{ size: 1 }}>
          The notes
        </StrataSection>,
        api,
      ),
    );

    await user.click(
      await screen.findByRole("button", {
        name: "Split Notes into its own column",
      }),
    );
    expect(api.focusColumn).toHaveBeenCalledWith(strataSplitKey("notes"));
    expect(api.registerSplit).toHaveBeenCalledWith(
      expect.objectContaining({
        id: "notes",
        parentKey: "habit",
        title: "Notes",
        size: 1,
      }),
      expect.any(Function),
    );
  });

  it("cannot be split out when fixed or empty", async () => {
    renderWithProviders(
      inStack(
        <>
          <StrataSection id="details" title="Details" fixed items={2}>
            The details
          </StrataSection>
          <StrataSection id="notes" title="Notes" items={0}>
            The notes
          </StrataSection>
        </>,
      ),
    );

    await screen.findByText("The notes");
    expect(screen.queryByRole("button", { name: /Split/u })).toBeNull();
    expect(
      screen.queryByRole("button", { name: /Collapse Details/u }),
    ).toBeNull();
  });

  it("draws its body in its column once split, and leaves a placeholder", async () => {
    const host = document.createElement("div");
    host.id = "split-host";
    document.body.appendChild(host);
    const registry = new StrataCommandsRegistry();
    const register = vi.spyOn(registry, "register");
    const api = columnsApi({
      splits: [{ id: "notes" }] as StrataColumnsApi["splits"],
      splitHost: () => host,
    });
    const { user } = renderWithProviders(
      <StrataCommandsContext.Provider value={registry}>
        {inStack(
          <StrataSection id="notes" title="Notes" items={2}>
            The notes
          </StrataSection>,
          api,
        )}
      </StrataCommandsContext.Provider>,
    );

    expect(host).toContainElement(await screen.findByText("The notes"));
    const commands = register.mock.calls[0][0].commands();
    expect(commands.map((it) => it.label)).toEqual(["Fold back"]);

    await user.click(
      screen.getByRole("button", { name: /notes · in its own column/u }),
    );
    expect(api.focusColumn).toHaveBeenCalledWith(strataSplitKey("notes"));
    host.remove();
  });
});
