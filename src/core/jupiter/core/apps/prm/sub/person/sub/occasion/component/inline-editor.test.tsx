import { OccasionKind, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { OccasionInlineEditor } from "#/core/apps/prm/sub/person/sub/occasion/component/inline-editor";
import { anOccasion } from "#/core/apps/prm/testing/prm";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof OccasionInlineEditor>;

const PATH = "/app/workspace/apps/prm/persons/3/occasions/o1";

function show(overrides: Partial<Props> = {}) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <OccasionInlineEditor
      action={PATH}
      topLevelInfo={makeTopLevelInfo()}
      occasion={anOccasion("o1", "20 Jun")}
      tags={[]}
      allTags={[]}
      inputsEnabled={true}
      {...overrides}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

function rows(): string[] {
  return [...document.querySelectorAll("[data-inline-row]")].map((row) =>
    row.getAttribute("data-inline-row")!,
  );
}

describe("OccasionInlineEditor", () => {
  it("shows the occasion's rows, with no Save", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Occasion o1",
    );
    expect(rows()).toEqual(["name", "kind", "date", "calendar"]);
    // The summary, beside the title, and the picked kind.
    expect(screen.getAllByText("Birthday")).toHaveLength(2);
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("says when it is not synced", async () => {
    show({
      occasion: anOccasion("o1", "20 Jun", {
        sync_pending_since: "2026-06-02T09:00:00Z" as never,
      }),
    });

    expect(await screen.findByText("Birthday · not synced")).toBeTruthy();
  });

  it("saves the name on Enter, as its row alone", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Name day{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Name day" });
  });

  it("changes the kind as its row", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Holiday" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "kind", kind: OccasionKind.HOLIDAY });
  });

  it("changes the date as its row", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("combobox", { name: "Birthday Month" }),
    );
    await user.click(screen.getByRole("option", { name: "November" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "date", date: "20 Nov" });
  });

  it("leaves out the calendar when it is off", async () => {
    show({
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([WorkspaceFeature.SCHEDULE]),
      }),
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(rows()).toEqual(["name", "kind", "date"]);
  });

  it("changes nothing of an archived occasion", async () => {
    show({ inputsEnabled: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Holiday" })).toBeDisabled();
  });
});
