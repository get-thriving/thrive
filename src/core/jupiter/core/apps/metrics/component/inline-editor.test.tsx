import {
  Eisen,
  MetricDirection,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { MetricInlineEditor } from "#/core/apps/metrics/component/inline-editor";
import { aMetric } from "#/core/apps/metrics/testing/metric";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof MetricInlineEditor>;

const PATH = "/app/workspace/apps/metrics/1/details";

const COLLECTED = aMetric("1", {
  collection_params: {
    period: RecurringTaskPeriod.WEEKLY,
    eisen: Eisen.REGULAR,
    difficulty: "easy",
  } as never,
});

function show(overrides: Partial<Props> = {}) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <MetricInlineEditor
      action={PATH}
      topLevelInfo={makeTopLevelInfo()}
      allTags={[]}
      tags={[]}
      inputsEnabled={true}
      metric={aMetric("1")}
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

describe("MetricInlineEditor", () => {
  it("shows a metric not collected without the collection's rows", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Weight",
    );
    expect(rows()).toEqual([
      "name",
      "key",
      "icon",
      "direction",
      "collection",
      "calendar",
    ]);
    expect(screen.getByText("Not collected")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("shows how a collected one is collected, and whether it is synced", async () => {
    show({
      metric: {
        ...COLLECTED,
        sync_pending_since: "2026-06-02T09:00:00Z" as never,
      },
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(rows()).toEqual([
      "name",
      "key",
      "icon",
      "direction",
      "collection",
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
    await user.type(name, "Body weight{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Body weight" });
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

  it("starts collecting, and shows the collection's rows", async () => {
    const { user, posts } = show();

    await user.click(
      within(row("collection")).getByRole("button", { name: "Daily" }),
    );

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "collection",
        collectionPeriod: RecurringTaskPeriod.DAILY,
      });
    expect(row("eisen")).toBeTruthy();
    expect(row("window")).toBeNull();
  });

  it("changes the direction as its row", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: "Up Is Good" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "direction",
        metricDirection: MetricDirection.UP_IS_GOOD,
      });
  });

  it("leaves out the calendar when it is off", async () => {
    show({
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([WorkspaceFeature.SCHEDULE]),
      }),
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(row("calendar")).toBeNull();
  });

  it("changes nothing for someone who may only read it", async () => {
    show({ inputsEnabled: false, metric: COLLECTED });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(
      within(row("collection")).getByRole("button", { name: "Daily" }),
    ).toBeDisabled();
  });
});
