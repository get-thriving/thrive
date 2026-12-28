import {
  Eisen,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { PersonInlineEditor } from "#/core/apps/prm/sub/person/component/inline-editor";
import { aCircle, aPerson } from "#/core/apps/prm/testing/prm";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof PersonInlineEditor>;

const PATH = "/app/workspace/apps/prm/persons/1";

const CAUGHT_UP = aPerson("1", {
  catch_up_params: {
    period: RecurringTaskPeriod.WEEKLY,
    eisen: Eisen.REGULAR,
    difficulty: "easy",
  } as never,
});

function show(overrides: Partial<Props> = {}) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <PersonInlineEditor
      action={PATH}
      topLevelInfo={makeTopLevelInfo()}
      person={aPerson("1")}
      contact={{ ref_id: "c1", name: "Grace" } as never}
      tags={[]}
      allTags={[]}
      location={null}
      allCircles={[aCircle("f", "Friends"), aCircle("w", "Work")]}
      personCircles={[]}
      circleRefIds={[]}
      maxCirclesPerPerson={3}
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

function row(id: string): HTMLElement {
  return document.querySelector<HTMLElement>(`[data-inline-row='${id}']`)!;
}

describe("PersonInlineEditor", () => {
  it("shows a person with no catch up without the catch up's rows", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Grace",
    );
    expect(rows()).toEqual(["name", "circles", "catch-up"]);
    expect(screen.getByText("No catch up")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("shows how often to catch up, and whether it is synced", async () => {
    show({
      person: {
        ...CAUGHT_UP,
        sync_pending_since: "2026-06-02T09:00:00Z" as never,
      },
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(rows()).toEqual([
      "name",
      "circles",
      "catch-up",
      "eisen",
      "difficulty",
      "window",
      "calendar",
    ]);
    expect(screen.getByText("Weekly · not synced")).toBeTruthy();
  });

  it("saves the name on Enter, as its row alone", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Grace Murray{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Grace Murray" });
    expect(posts.all).toHaveLength(1);
  });

  it("holds an empty name", async () => {
    const { user, posts } = show();

    await user.clear(await screen.findByRole("textbox", { name: "Name" }));
    await user.keyboard("{Enter}");

    await expect
      .poll(() => row("name").getAttribute("data-inline-state"))
      .toBe("held");
    expect(posts.all).toHaveLength(0);
  });

  it("puts the person in a circle as its row", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("combobox", { name: "Circles" }));
    await user.click(screen.getByRole("option", { name: "Work" }));

    await expect
      .poll(() => posts.last(), { timeout: 3000 })
      .toEqual({ intent: "row", row: "circles", circleRefIds: "w" });
  });

  it("starts catching up, and shows the catch up's rows", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("catch-up")).getByRole("button", { name: "Daily" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "catch-up",
        catchUpPeriod: RecurringTaskPeriod.DAILY,
      });
    expect(row("eisen")).toBeTruthy();
    expect(row("window")).toBeNull();
  });

  it("leaves out the calendar when it is off", async () => {
    show({
      person: CAUGHT_UP,
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([WorkspaceFeature.SCHEDULE]),
      }),
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(row("calendar")).toBeNull();
  });

  it("keeps the circles of another workspace as they are", async () => {
    show({
      circleRefIds: ["x"],
      personCircles: [aCircle("x", "Their friends")],
    });

    expect(
      await screen.findByRole("combobox", { name: "Circles" }),
    ).toBeDisabled();
  });

  it("changes nothing for someone who may only read it", async () => {
    show({ inputsEnabled: false, person: CAUGHT_UP });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(
      within(row("catch-up")).getByRole("button", { name: "Daily" }),
    ).toBeDisabled();
  });
});
