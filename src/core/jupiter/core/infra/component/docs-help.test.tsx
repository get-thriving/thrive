import { DocsHelpSubject } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DocsHelp } from "#/core/infra/component/docs-help";
import { renderWithProviders } from "#/core/testing/render";

async function helpFor(subject: DocsHelpSubject): Promise<string> {
  const { unmount } = renderWithProviders(
    <DocsHelp subject={subject} size="small" theId="help" />,
  );
  const href = (await screen.findByRole("link")).getAttribute("href")!;
  unmount();
  return href;
}

describe("DocsHelp", () => {
  it("opens the page of the docs about the subject", async () => {
    expect(await helpFor(DocsHelpSubject.HABITS)).toBe(
      "https://docs.example/concepts/habits",
    );
    expect(await helpFor(DocsHelpSubject.PRM_OCCASIONS)).toBe(
      "https://docs.example/concepts/prm/occasions",
    );
    expect(await helpFor(DocsHelpSubject.ROOT)).toBe("https://docs.example/");
  });

  it("has a page for every subject", async () => {
    for (const subject of Object.values(DocsHelpSubject)) {
      expect(await helpFor(subject)).not.toContain("undefined");
    }
  });
});
