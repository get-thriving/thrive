import type { UserLight } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DocsLinkRow, DocsRow } from "#/core/apps/docs/component/docs-row";
import { aDir, aDocEntry } from "#/core/apps/docs/testing/dir";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

const ENTRY = aDocEntry(
  "5",
  "Morning pages",
  { created: "2026-06-01T09:00:00Z", modified: "2026-06-10T09:00:00Z" },
  [aTag("t1", "health")],
  "Walk at dawn, then write",
);

const SOMEONE_ELSE = {
  ref_id: "9",
  name: "Grace",
  email_address: "grace@example.com",
} as UserLight;

describe("DocsRow", () => {
  it("shows a doc's name, tags and how it starts, and leads to it", async () => {
    renderWithProviders(
      <DocsRow
        entityId="doc-5"
        to="/docs/doc/5"
        item={ENTRY.doc}
        tags={ENTRY.tags}
        note={ENTRY.note}
      />,
      { path: "/docs" },
    );

    const link = await screen.findByRole("link", { name: /Morning pages/u });
    expect(link.getAttribute("href")).toBe("/docs/doc/5");
    expect(screen.getByText("#health")).toBeTruthy();
    expect(screen.getByText("Walk at dawn, then write")).toBeTruthy();
    expect(screen.queryByText("📁")).toBeNull();
  });

  it("marks a folder, and names its owner when it is someone else", async () => {
    const dir = aDir("3", "Recipes", "1");
    renderWithProviders(
      <DocsRow
        entityId="dir-3"
        to="/docs/3"
        item={dir}
        isDir
        owner={SOMEONE_ELSE}
        tags={[]}
      />,
      { path: "/docs" },
    );

    expect(await screen.findByText("Recipes")).toBeTruthy();
    expect(screen.getByText("📁")).toBeTruthy();
    expect(screen.getByText("From @Grace")).toBeTruthy();
  });

  it("names no owner when it is the user's own", async () => {
    renderWithProviders(
      <DocsRow
        entityId="dir-3"
        to="/docs/3"
        item={aDir("3", "Recipes", "1")}
        isDir
        owner={{ ...SOMEONE_ELSE, ref_id: "1" } as UserLight}
        tags={[]}
      />,
      { path: "/docs" },
    );

    expect(await screen.findByText("Recipes")).toBeTruthy();
    expect(screen.queryByText(/^From @/u)).toBeNull();
  });

  it.each([
    { where: "beside the name on a big screen", phone: false, last: false },
    { where: "under the name on a phone", phone: true, last: true },
  ])("puts the tags $where", async ({ phone, last }) => {
    renderWithProviders(
      <DocsRow
        entityId="doc-5"
        to="/docs/doc/5"
        item={ENTRY.doc}
        tags={ENTRY.tags}
        note={null}
      />,
      { path: "/docs", wrapper: phone ? OnAPhone : undefined },
    );

    // Beside the name, the tags come before when the doc last changed; under
    // it, they are a row of their own, the last of the card.
    const link = await screen.findByRole("link", { name: /Morning pages/u });
    expect(link.textContent?.endsWith("#health")).toBe(last);
  });
});

describe("DocsLinkRow", () => {
  it("leads elsewhere, with its glyph", async () => {
    renderWithProviders(
      <DocsLinkRow entityId="up" to="/docs/1" label="Up a folder" glyph="⬆" />,
      { path: "/docs/3" },
    );

    const link = await screen.findByRole("link", { name: /Up a folder/u });
    expect(link.getAttribute("href")).toBe("/docs/1");
    expect(screen.getByText("⬆")).toBeTruthy();
  });

  it("leads elsewhere, with only its label", async () => {
    renderWithProviders(
      <DocsLinkRow entityId="mine" to="/docs" label="My docs" />,
      { path: "/docs/3" },
    );

    expect(
      (await screen.findByRole("link", { name: "My docs" })).getAttribute(
        "href",
      ),
    ).toBe("/docs");
  });
});
