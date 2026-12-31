import type { Tag } from "@jupiter/webapi-client";
import { act, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { renderWithProviders } from "#/core/testing/render";

const ALL = [
  { ref_id: "1", name: "health" },
  { ref_id: "2", name: "work" },
] as Tag[];

// The upsert route, which holds each save until the test lets it go.
function saveRoute() {
  const saves: string[] = [];
  const pending: Array<() => void> = [];
  return {
    saves,
    release: () => act(() => pending.shift()!()),
    route: {
      path: "/app/workspace/core/tags/upsert-tags",
      action: async ({ request }: { request: Request }) => {
        const form = await request.formData();
        expect(form.get("owner")).toBe("Habit:std:3");
        saves.push(form.get("tags") as string);
        await new Promise<void>((resolve) => pending.push(resolve));
        return { theType: "no-error-no-data" };
      },
    },
  };
}

function sent(): string {
  return document.querySelector<HTMLInputElement>("input[name='tags']")!.value;
}

describe("TagsEditor", () => {
  it("saves each change, one at a time, and says saved only when the last is back", async () => {
    const server = saveRoute();
    const { user } = renderWithProviders(
      <TagsEditor
        name="tags"
        allTags={ALL}
        defaultValue={["1"]}
        inputsEnabled
        owner="Habit:std:3"
      />,
      { routes: [server.route] },
    );

    expect(sent()).toBe("health");
    const field = await screen.findByRole("combobox", { name: "Tags" });
    await user.click(field);
    await user.click(screen.getByRole("option", { name: "work" }));
    await waitFor(() => expect(server.saves).toEqual(["health,work"]));
    expect(screen.getByText("Saving...")).toBeTruthy();

    // A second change while the first is on its way waits for it.
    await user.type(field, "Fresh{Enter}");
    expect(sent()).toBe("health,work,Fresh");
    expect(server.saves).toHaveLength(1);

    server.release();
    await waitFor(() => expect(server.saves).toHaveLength(2));
    expect(server.saves[1]).toBe("health,work,Fresh");
    expect(screen.queryByText("Saved!")).toBeNull();

    server.release();
    expect(await screen.findByText("Saved!")).toBeTruthy();
    expect(screen.queryByText("Saving...")).toBeNull();
  });

  it("keeps the ones linked from elsewhere, and cannot change what another user owns", async () => {
    renderWithProviders(
      <TagsEditor
        name="tags"
        allTags={[]}
        linkedTags={ALL}
        defaultValue={["2"]}
        inputsEnabled
        entityOwnerRefId="9"
        owner="Habit:std:3"
      />,
    );

    expect(await screen.findByText("work")).toBeTruthy();
    expect(sent()).toBe("work");
    expect(screen.getByRole("combobox", { name: "Tags" })).toHaveAttribute(
      "readonly",
    );
  });
});
