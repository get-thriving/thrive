import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DirSelect } from "#/core/apps/docs/sub/dir/component/select";
import { aDir } from "#/core/apps/docs/testing/dir";
import { renderWithProviders } from "#/core/testing/render";

// Root > Work > Projects, and Root > Home.
const ROOT = aDir("1", "Root", null);
const WORK = aDir("2", "Work", "1");
const PROJECTS = aDir("3", "Projects", "2");
const HOME = aDir("4", "Home", "1");
const ALL = [PROJECTS, HOME, WORK, ROOT];

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='parent']")!
    .value;
}

describe("DirSelect", () => {
  it("lists the folders as a tree, and picks one", async () => {
    const onChange = vi.fn();
    const { user } = renderWithProviders(
      <DirSelect
        name="parent"
        label="Folder"
        inputsEnabled
        disabled={false}
        allDirs={ALL}
        onChange={onChange}
      />,
    );

    // With nothing picked, the first folder in the tree is.
    const field = await screen.findByRole("combobox", { name: "Folder" });
    expect(field).toHaveValue("Root");
    expect(value()).toBe("1");

    await user.click(field);
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual([" Root", "- Home", "- Work", "-- Projects"]);
    await user.click(screen.getByRole("option", { name: "-- Projects" }));
    expect(field).toHaveValue("Projects");
    expect(value()).toBe("3");
    expect(onChange).toHaveBeenCalledWith("3");
  });

  it("leaves out a folder and what is under it, but shows where it is now", async () => {
    const { user } = renderWithProviders(
      <DirSelect
        name="parent"
        label="Folder"
        inputsEnabled
        disabled={false}
        allDirs={ALL}
        excludeSubtreeRootRefId="2"
        defaultValue="3"
      />,
    );

    const field = await screen.findByRole("combobox", { name: "Folder" });
    expect(field).toHaveValue("Projects");
    await user.click(field);
    expect(
      screen.getAllByRole("option").map((option) => option.textContent),
    ).toEqual(["-- Projects", " Root", "- Home"]);
  });

  it("follows the folder it is given, and names one it does not know", async () => {
    const { unmount } = renderWithProviders(
      <DirSelect
        name="parent"
        label="Folder"
        inputsEnabled
        disabled={false}
        allDirs={ALL}
        value="4"
      />,
    );
    expect(await screen.findByRole("combobox", { name: "Folder" })).toHaveValue(
      "Home",
    );
    unmount();

    renderWithProviders(
      <DirSelect
        name="parent"
        label="Folder"
        inputsEnabled
        disabled
        allDirs={ALL}
        value="99"
      />,
    );
    const field = await screen.findByRole("combobox", { name: "Folder" });
    expect(field).toHaveValue("Folder");
    expect(field).toBeDisabled();
    expect(value()).toBe("99");
  });
});
