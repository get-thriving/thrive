import {
  AccessLevel,
  type AccessStatus,
  type EntityId,
  NamedEntityTag,
  type PublishEntity,
  PublishEntityStatus,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { useEntityViews } from "#/core/infra/component/layout/use-entity-views";
import { strataSplitKey } from "#/core/infra/strata/strata-columns-with-splits";
import { renderWithProviders } from "#/core/testing/render";

vi.mock("#/core/infra/component/layout/entity-mutation-history-panel", () => ({
  EntityMutationHistoryPanel: () => <p>the history</p>,
}));
vi.mock("#/core/common/sub/publish/components/publish-panel", () => ({
  PublishPanel: () => <p>the publishing</p>,
}));
vi.mock("#/core/common/sub/access/components/access-panel", () => ({
  AccessPanel: () => <p>the access</p>,
}));

type Config = Parameters<typeof useEntityViews>[0];

function Views(props: Config) {
  const views = useEntityViews(props);
  return (
    <>
      <p>{views.any ? "has views" : "no views"}</p>
      <p>{views.replacesContent ? "replaces content" : "keeps content"}</p>
      <div role="group" aria-label="Buttons">
        {views.buttons}
      </div>
      <ul aria-label="Menu">
        {views.entries.map((entry) => (
          <li key={entry.id}>
            <button disabled={entry.disabled} onClick={entry.onSelect}>
              {entry.label}
            </button>
          </li>
        ))}
      </ul>
      {views.chips.map((chip) => (
        <button key={chip.id} title={chip.title} onClick={chip.onClick}>
          chip {chip.label}
        </button>
      ))}
      {views.bodies}
    </>
  );
}

const HABIT: Config = {
  home: "leaf",
  idPrefix: "habit",
  parentKey: "habit",
  entityType: NamedEntityTag.HABIT,
  entityRefId: "3" as EntityId,
  inputsEnabled: true,
  history: true,
  publishable: true,
  accessable: true,
  returnLocation: "/habits/3",
};

function buttons() {
  return within(screen.getByRole("group", { name: "Buttons" }));
}

function menu() {
  return within(screen.getByRole("list", { name: "Menu" }));
}

function columnsApi(overrides: Partial<StrataColumnsApi> = {}) {
  return {
    phone: false,
    splits: [],
    registerSplit: vi.fn(() => () => {}),
    splitHost: () => null,
    focusColumn: vi.fn(),
    ...overrides,
  } as unknown as StrataColumnsApi;
}

describe("useEntityViews", () => {
  it("has buttons for its views outside the columns, which open them in place", async () => {
    const { user } = renderWithProviders(<Views {...HABIT} />);

    await screen.findByText("has views");
    const history = buttons().getByRole("button", { name: "History" });
    expect(history).toHaveAttribute("aria-pressed", "false");
    expect(screen.getByText("keeps content")).toBeTruthy();

    await user.click(history);
    expect(await screen.findByText("the history")).toBeTruthy();
    expect(buttons().getByRole("button", { name: "History" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(screen.getByText("replaces content")).toBeTruthy();
  });

  it("offers in its menu only what the entity has", async () => {
    const { user } = renderWithProviders(
      <Views {...HABIT} publishable={false} returnLocation={undefined} />,
    );

    await screen.findByText("has views");
    expect(menu().getByRole("button", { name: "Publish" })).toBeDisabled();
    expect(menu().getByRole("button", { name: "Access" })).toBeDisabled();
    expect(buttons().queryByRole("button", { name: "Publish" })).toBeNull();

    await user.click(menu().getByRole("button", { name: "History" }));
    expect(await screen.findByText("Close History")).toBeTruthy();
  });

  it("has nothing without an entity", async () => {
    renderWithProviders(<Views {...HABIT} entityRefId={undefined} />);

    expect(await screen.findByText("no views")).toBeTruthy();
    expect(screen.queryAllByRole("button")).toHaveLength(0);
  });

  it("opens a view as a column of its own beside the entity, in the columns", async () => {
    const host = document.createElement("div");
    document.body.appendChild(host);
    const api = columnsApi({
      splits: [{ id: "leaf-publish" }] as StrataColumnsApi["splits"],
      splitHost: () => host,
    });
    const { user } = renderWithProviders(
      <StrataColumnsContext.Provider value={api}>
        <Views {...HABIT} />
      </StrataColumnsContext.Provider>,
    );

    await screen.findByText("has views");
    expect(api.registerSplit).toHaveBeenCalledTimes(3);
    expect(api.registerSplit).toHaveBeenCalledWith(
      expect.objectContaining({ id: "leaf-publish", parentKey: "habit" }),
      expect.any(Function),
    );
    // No buttons of its own: the column's header has the menu.
    expect(buttons().queryAllByRole("button")).toHaveLength(0);

    await user.click(menu().getByRole("button", { name: "Publish" }));
    expect(api.focusColumn).toHaveBeenCalledWith(
      strataSplitKey("leaf-publish"),
    );
    expect(host).toContainElement(await screen.findByText("the publishing"));
    expect(screen.getByText("keeps content")).toBeTruthy();
    host.remove();
  });

  it("has chips for what is published or shared, which open its view", async () => {
    const { user } = renderWithProviders(
      <Views
        {...HABIT}
        publishEntity={
          { status: PublishEntityStatus.ACTIVE } as unknown as PublishEntity
        }
        accessStatus={
          { access_level: AccessLevel.READER } as unknown as AccessStatus
        }
      />,
    );

    await user.click(
      await screen.findByRole("button", { name: "chip shared" }),
    );
    expect(await screen.findByText("the access")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "chip published" }));
    expect(await screen.findByText("the publishing")).toBeTruthy();
  });
});
