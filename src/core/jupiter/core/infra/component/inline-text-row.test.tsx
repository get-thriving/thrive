import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  InlineTextRow,
  needsText,
} from "#/core/infra/component/inline-text-row";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PATH = "/app/workspace/things/1";

function show(props: { multiline?: boolean; inputsEnabled?: boolean } = {}) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const rendered = renderWithProviders(
    <InlineTextRow
      action={PATH}
      row="name"
      field="name"
      label="Name"
      saved="Old"
      inputsEnabled={props.inputsEnabled ?? true}
      validate={needsText("A thing needs a name")}
      multiline={props.multiline}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

const state = () =>
  document
    .querySelector("[data-inline-row='name']")
    ?.getAttribute("data-inline-state");

describe("InlineTextRow", () => {
  it("saves the text on Enter, as its row", async () => {
    const { user, posts } = show();

    const box = await screen.findByRole("textbox", { name: "Name" });
    expect(box).toHaveValue("Old");
    await user.clear(box);
    await user.type(box, "New{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "New" });
  });

  it("saves it when it loses the focus", async () => {
    const { user, posts } = show();

    await user.type(await screen.findByRole("textbox", { name: "Name" }), "er");
    await user.tab();

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Older" });
  });

  it("holds a text it would refuse", async () => {
    const { user, posts } = show();

    await user.clear(await screen.findByRole("textbox", { name: "Name" }));
    await user.keyboard("{Enter}");

    await expect.poll(state).toBe("held");
    expect(posts.all).toHaveLength(0);
  });

  it("takes a new line in a box of several, saving on leaving it", async () => {
    const { user, posts } = show({ multiline: true });

    const box = await screen.findByRole("textbox", { name: "Name" });
    await user.type(box, "{Enter}line");
    expect(posts.all).toHaveLength(0);
    await user.tab();

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Old\nline" });
  });

  it("changes nothing when inputs are off", async () => {
    show({ inputsEnabled: false });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });
});
