import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { InboxTaskNamespaceTag } from "#/core/common/sub/inbox_tasks/component/namespace-tag";
import {
  HABIT,
  SLACK_TASK,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { inboxTaskNamespaceName } from "#/core/common/sub/inbox_tasks/namespace";
import { renderWithProviders } from "#/core/testing/render";

describe("InboxTaskNamespaceTag", () => {
  it("names where a task came from, in a colour by its kind", async () => {
    renderWithProviders(
      <>
        <InboxTaskNamespaceTag namespace={HABIT} />
        <InboxTaskNamespaceTag namespace={SLACK_TASK} />
      </>,
    );

    expect(
      (await screen.findByText(inboxTaskNamespaceName(HABIT))).closest(
        ".MuiChip-root",
      )!.className,
    ).toContain("MuiChip-colorWarning");
    expect(
      screen
        .getByText(inboxTaskNamespaceName(SLACK_TASK))
        .closest(".MuiChip-root")!.className,
    ).toContain("MuiChip-colorError");
  });
});
