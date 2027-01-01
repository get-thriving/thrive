import type { AspectSummary } from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { InitiativeInlineEditor } from "#/core/apps/initiatives/component/inline-editor";
import { anInitiative } from "#/core/apps/initiatives/testing/initiative";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { aUser } from "#/core/users/testing/user";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

type Props = ComponentProps<typeof InitiativeInlineEditor>;

const PATH = "/app/workspace/apps/initiatives/1";
const ASPECTS = [
  anAspect("1", "Life", null),
  anAspect("2", "Health", "1"),
] as AspectSummary[];

function show(overrides: Partial<Props> = {}, phone = false) {
  const posts = recordPosts({ theType: "no-error-some-data", data: {} });
  const Shell = phone ? OnAPhone : "div";
  const rendered = renderWithProviders(
    <Shell>
      <InitiativeInlineEditor
        action={PATH}
        topLevelInfo={makeTopLevelInfo()}
        lifePlan={aLifePlan()}
        allAspects={ASPECTS}
        allChapters={[]}
        allGoals={[]}
        allMilestones={[]}
        allTags={[]}
        tags={[]}
        allContacts={[]}
        contacts={[]}
        location={null}
        inputsEnabled={true}
        entityOwner={aUser() as never}
        initiative={anInitiative("1", "Health", { aspect_ref_id: "2" })}
        {...overrides}
      />
    </Shell>,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

const rows = () =>
  [...document.querySelectorAll("[data-inline-row]")].map((row) =>
    row.getAttribute("data-inline-row"),
  );

describe("InitiativeInlineEditor", () => {
  it.each([false, true])("shows the initiative (phone: %s)", async (phone) => {
    show({}, phone);

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "Health",
    );
    expect(rows()).toEqual(["name", "key", "dates", "life-plan"]);
  });

  it("saves the name when it is left or on Enter, but not an empty one", async () => {
    const { user, posts } = show();
    const name = await screen.findByRole("textbox", { name: "Name" });

    await user.clear(name);
    await user.type(name, "{Enter}");
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Not saved: An initiative needs a name",
    );
    expect(posts.all).toEqual([]);

    await user.type(name, "Health first{Enter}");
    await expect
      .poll(() => posts.last())
      .toMatchObject({ row: "name", name: "Health first" });

    await user.type(name, "!");
    await user.tab();
    await expect.poll(() => posts.last()?.name).toBe("Health first!");
  });

  it("saves the key", async () => {
    const { user, posts } = show();

    const key = within(await screen.findByRole("group", { name: "Key" }));
    await user.click(key.getByRole("button"));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ row: "key", isKey: "true" });
  });

  it("saves both dates together, in their order", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Ends: Dec 2026" }),
    );
    await user.click(await screen.findByRole("button", { name: "Q3 2026" }));
    await expect
      .poll(() => posts.last())
      .toMatchObject({
        row: "dates",
        startDate: "2026-01",
        endDate: "2026-Q3",
      });

    await user.click(
      await screen.findByRole("button", { name: "Starts: Jan 2026" }),
    );
    await user.click(await screen.findByRole("button", { name: "Nov 2026" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Not saved: It would end before it starts",
    );
    expect(posts.all).toHaveLength(1);
  });

  it("saves the aspect, and what goes with it, once", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByLabelText("Aspect"));
    await user.click(await screen.findByRole("option", { name: /Life/u }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ row: "life-plan", aspect: "1", chapter: "", goal: "" });
  });

  it("has no place in the life plan without one", async () => {
    show({
      topLevelInfo: makeTopLevelInfo({
        workspace: aWorkspace([WorkspaceFeature.LIFE_PLAN]),
      }),
    });

    await screen.findByRole("textbox", { name: "Name" });
    expect(rows()).toEqual(["name", "key", "dates"]);
  });
});
