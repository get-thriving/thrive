import {
  AccessLevel,
  type AccessStatus,
  type EntityId,
  NamedEntityTag,
  type PublishEntity,
  PublishEntityStatus,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PublishPanel } from "#/core/common/sub/publish/components/publish-panel";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";

function aPublishEntity(status: PublishEntityStatus): PublishEntity {
  return {
    ref_id: "9",
    external_id: "abc123",
    status,
  } as unknown as PublishEntity;
}

function hidden(name: string): string | null {
  return (
    document.querySelector<HTMLInputElement>(`input[name='${name}']`)?.value ??
    null
  );
}

function show(
  publishEntity: PublishEntity | null,
  accessStatus?: AccessStatus | null,
) {
  return renderWithProviders(
    <PublishPanel
      entityType={NamedEntityTag.DOC}
      entityRefId={"3" as EntityId}
      topLevelInfo={makeTopLevelInfo()}
      inputsEnabled
      publishEntity={publishEntity}
      accessStatus={accessStatus}
    />,
  );
}

describe("PublishPanel", () => {
  it("offers to publish what is not yet", async () => {
    show(null);

    expect(
      await screen.findByText(
        "Publish this entity to share a read-only link with others.",
      ),
    ).toBeTruthy();
    expect(screen.getByRole("button", { name: "Publish" })).toBeEnabled();
    expect(hidden("publishOwner")).toBe("Doc:std:3");
    expect(hidden("publishEntityRefId")).toBeNull();
  });

  it("lets only the owner publish", async () => {
    show(null, {
      access_level: AccessLevel.WRITER,
    } as AccessStatus);

    expect(
      await screen.findByText("Only the owner of this entity can publish it."),
    ).toBeTruthy();
    expect(screen.getByRole("button", { name: "Publish" })).toBeDisabled();
  });

  it("shows the public link of what is published, to copy and to view", async () => {
    const { user } = show(aPublishEntity(PublishEntityStatus.ACTIVE));

    expect(await screen.findByText("active")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Move to Draft" })).toBeTruthy();
    const url = document.querySelector<HTMLInputElement>(
      "input[name='publicUrl']",
    )!.value;
    expect(url).toBe("https://published.example/publish/abc123");
    expect(
      screen.getByRole("link", { name: "View" }).getAttribute("href"),
    ).toBe(url);
    expect(hidden("publishEntityRefId")).toBe("9");

    await user.click(screen.getByRole("button", { name: "Copy" }));
    // user-event puts in a clipboard of its own.
    expect(await navigator.clipboard.readText()).toBe(url);
    expect(
      await screen.findByRole("button", { name: "Copied" }),
    ).toBeDisabled();
  });

  it("offers to make a draft active, with nothing to share yet", async () => {
    show(aPublishEntity(PublishEntityStatus.DRAFT));

    expect(
      await screen.findByRole("button", { name: "Move to Active" }),
    ).toBeTruthy();
    expect(screen.getByRole("button", { name: "Copy" })).toBeDisabled();
  });
});
