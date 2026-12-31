import type { Tag, UserLight } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { JournalEditor } from "#/core/apps/journals/component/editor";
import { aJournal } from "#/core/apps/journals/testing/journal";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const PATH = "/app/workspace/apps/journals/1";
const HEALTH = { ref_id: "9", name: "Health" } as Tag;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(
  corePropertyEditable: boolean,
  inputsEnabled = true,
  entityOwner?: UserLight,
) {
  const posts = recordPosts({ theType: "no-error-no-data" });
  const rendered = renderWithProviders(
    <JournalEditor
      action={PATH}
      journal={aJournal("1")}
      tags={[HEALTH]}
      allTags={[HEALTH]}
      inputsEnabled={inputsEnabled}
      corePropertyEditable={corePropertyEditable}
      topLevelInfo={makeTopLevelInfo()}
      entityOwner={entityOwner}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

describe("JournalEditor", () => {
  it("shows the date and period of a journal one may change, with no Save", async () => {
    show(true);

    await screen.findByText("Properties");
    expect(input("rightNow").value).toBe("2026-06-15");
    expect(input("rightNow")).toBeEnabled();
    expect(input("period").value).toBe(RecurringTaskPeriod.WEEKLY);
    expect(input("tags").value).toBe("Health");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(
      screen.queryByRole("button", { name: "Change Time Config" }),
    ).toBeNull();
    expect(screen.getByRole("button", { name: "Refresh Stats" })).toBeEnabled();
  });

  it("saves the date as its row", async () => {
    const { posts } = show(true);

    await screen.findByText("Properties");
    fireEvent.change(input("rightNow"), { target: { value: "2026-06-22" } });

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "right-now", rightNow: "2026-06-22" });
  });

  it("saves the period as its row", async () => {
    const { user, posts } = show(true);

    await user.click(await screen.findByRole("button", { name: "Monthly" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "period",
        period: RecurringTaskPeriod.MONTHLY,
      });
  });

  it("holds a date cleared", async () => {
    const { posts } = show(true);

    await screen.findByText("Properties");
    fireEvent.change(input("rightNow"), { target: { value: "" } });

    expect(await screen.findByText(/A journal needs a date/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("keeps the date and period of a generated journal", async () => {
    show(false);

    await screen.findByText("Properties");
    expect(input("rightNow")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Monthly" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Refresh Stats" })).toBeEnabled();
  });

  it("changes nothing when inputs are off", async () => {
    show(true, false);

    await screen.findByText("Properties");
    expect(input("rightNow")).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Refresh Stats" }),
    ).toBeDisabled();
  });
});
