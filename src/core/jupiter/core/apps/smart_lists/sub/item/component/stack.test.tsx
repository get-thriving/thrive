import type { Contact, EntityName, Tag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SmartListItemStack } from "#/core/apps/smart_lists/sub/item/component/stack";
import { aSmartListItem } from "#/core/apps/smart_lists/testing/smart-list-item";
import { renderWithProviders } from "#/core/testing/render";

describe("SmartListItemStack", () => {
  it("links each item, with its tags and contacts", async () => {
    renderWithProviders(
      <SmartListItemStack
        items={[
          aSmartListItem("1"),
          aSmartListItem("2", { name: "Read Persuasion" as never }),
        ]}
        linkOf={(item) => `/smart-list/x/${item.ref_id}`}
        genericTagsByItemRefId={{
          "1": [{ ref_id: "t1", name: "Novel" as EntityName } as Tag],
        }}
        contactsByItemRefId={{
          "2": [{ ref_id: "c1", name: "Ana Cruz" as EntityName } as Contact],
        }}
      />,
    );

    const links = await screen.findAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/smart-list/x/1",
      "/smart-list/x/2",
    ]);
    expect(links[0]).toHaveTextContent("Read Middlemarch");
    expect(links[0]).toHaveTextContent("Novel");
    expect(links[1]).toHaveTextContent("Ana Cruz");
  });
});
