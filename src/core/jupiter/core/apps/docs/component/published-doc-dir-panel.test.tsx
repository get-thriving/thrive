import type { Tag } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PublishedDocDirPanel } from "#/core/apps/docs/component/published-doc-dir-panel";
import {
  aDir,
  aDirLoad,
  aDocEntry,
  aSubdirEntry,
} from "#/core/apps/docs/testing/dir";
import { renderWithProviders } from "#/core/testing/render";

const HEALTH = { ref_id: "9", name: "Health" } as Tag;
const WORK_TAG = { ref_id: "8", name: "Work" } as Tag;

// The published folder is 2, "Shared", under the root 1; 5 is under it.
const SHARED = aDir("2", "Shared", "1");
const NOTES = aDir("5", "Notes", "2", {
  created_time: "2026-01-05T09:00:00Z" as never,
  last_modified_time: "2026-06-10T09:00:00Z" as never,
});
const OLD = aDir("6", "Old", "2", {
  created_time: "2026-02-05T09:00:00Z" as never,
  last_modified_time: "2026-03-01T09:00:00Z" as never,
});

const PLAN = aDocEntry(
  "10",
  "Plan",
  { created: "2026-01-01T09:00:00Z", modified: "2026-06-12T09:00:00Z" },
  [HEALTH],
  "Walk every day",
);
const BUDGET = aDocEntry(
  "11",
  "Budget",
  { created: "2026-02-01T09:00:00Z", modified: "2026-05-01T09:00:00Z" },
  [WORK_TAG],
  "",
);

function names(): string[] {
  return screen
    .getAllByRole("link")
    .filter((link) => link.getAttribute("href")?.startsWith("/doc/dirtree/"))
    .map((link) => link.querySelector(".MuiTypography-root")!.textContent!);
}

function show(path: string, dir = SHARED, returnLocation?: string) {
  return renderWithProviders(
    <PublishedDocDirPanel
      externalId="abc"
      publishedRootDirRefId="2"
      dirLoad={aDirLoad(
        dir,
        dir === SHARED
          ? [aSubdirEntry(OLD), aSubdirEntry(NOTES, [HEALTH])]
          : [],
        dir === SHARED ? [BUDGET, PLAN] : [],
      )}
      allTags={[HEALTH, WORK_TAG]}
      returnLocation={returnLocation}
    />,
    { path },
  );
}

describe("PublishedDocDirPanel", () => {
  it("lists the published folder's subfolders and docs, last modified first", async () => {
    show("/doc/dirtree/abc/2");

    expect(await screen.findByText("Shared")).toBeTruthy();
    expect(names()).toEqual(["Notes", "Old", "Plan", "Budget"]);
    expect(
      screen.getByRole("link", { name: /Notes/u }).getAttribute("href"),
    ).toBe("/doc/dirtree/abc/5");
    const plan = screen.getByRole("link", { name: /Plan/u });
    expect(plan.getAttribute("href")).toBe("/doc/dirtree/abc/2/10");
    expect(within(plan).getByText("Walk every day")).toBeTruthy();
    expect(within(plan).getByText("#Health")).toBeTruthy();
    // There is no going up from the published folder.
    expect(screen.queryByText("..")).toBeNull();
  });

  it("sorts by the order picked", async () => {
    const { user } = show("/doc/dirtree/abc/2");

    await user.click(await screen.findByRole("combobox", { name: "Sort" }));
    await user.click(screen.getByRole("option", { name: "Name (A–Z)" }));
    expect(names()).toEqual(["Notes", "Old", "Budget", "Plan"]);

    await user.click(screen.getByRole("combobox", { name: "Sort" }));
    await user.click(
      screen.getByRole("option", { name: "Creation date (oldest first)" }),
    );
    expect(names()).toEqual(["Notes", "Old", "Plan", "Budget"]);

    await user.click(screen.getByRole("combobox", { name: "Sort" }));
    await user.click(
      screen.getByRole("option", { name: "Last modified (oldest first)" }),
    );
    expect(names()).toEqual(["Old", "Notes", "Budget", "Plan"]);
  });

  it("shows only what has a tag picked", async () => {
    const { user } = show("/doc/dirtree/abc/2");

    await user.click(await screen.findByRole("combobox", { name: "Tags" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: /Work/u,
      }),
    );
    expect(names()).toEqual(["Budget"]);
  });

  it("goes back up from a folder under the published one", async () => {
    show("/doc/dirtree/abc/5", NOTES, "/doc/dirtree/abc/2");

    expect(await screen.findByText("..")).toBeTruthy();
    expect(screen.getByText("..").closest("a")!.getAttribute("href")).toBe(
      "/doc/dirtree/abc/2",
    );
    // An empty folder one can go up from needs no word that it is empty.
    expect(screen.queryByText("Empty Folder")).toBeNull();
  });

  it("says when the published folder is empty", async () => {
    renderWithProviders(
      <PublishedDocDirPanel
        externalId="abc"
        publishedRootDirRefId="2"
        dirLoad={aDirLoad(SHARED, [], [])}
        allTags={[]}
      />,
      { path: "/doc/dirtree/abc/2" },
    );

    expect(await screen.findByText("Empty Folder")).toBeTruthy();
  });
});
