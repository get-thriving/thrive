import type { Contact, Tag } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PersonEditor } from "#/core/apps/prm/sub/person/component/editor";
import { aCircle, aPerson } from "#/core/apps/prm/testing/prm";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const GRACE = { ref_id: "5", name: "Grace" } as Contact;
const HEALTH = { ref_id: "9", name: "Health" } as Tag;
const FAMILY = aCircle("1", "Family");
const WORK = aCircle("2", "Work");
// A circle of the person's owner, which the viewer does not have.
const THEIR_FRIENDS = aCircle("7", "Their friends");

function input(name: string): HTMLInputElement | null {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`);
}

describe("PersonEditor", () => {
  it("edits a person's name, tags and circles, and turns on a catch up", async () => {
    const { user } = renderWithProviders(
      <PersonEditor
        person={aPerson("3")}
        contact={GRACE}
        tags={[HEALTH]}
        allTags={[HEALTH]}
        allCircles={[FAMILY, WORK]}
        personCircles={[FAMILY]}
        circleRefIds={["1"]}
        maxCirclesPerPerson={3}
        inputsEnabled
        topLevelInfo={makeTopLevelInfo()}
        actionResult={aFieldError("/circle_ref_ids", "Too many circles")}
      />,
    );

    expect(await screen.findByText("Too many circles")).toBeTruthy();
    expect(input("name")!.value).toBe("Grace");
    expect(input("tags")!.value).toBe("Health");
    expect(input("circleRefIds")!.value).toBe("1");
    const circles = screen.getByRole("combobox", { name: "Circles" });
    expect(circles).toBeEnabled();
    await user.click(circles);
    await user.click(screen.getByRole("option", { name: "Work" }));
    expect(input("circleRefIds")!.value).toBe("1,2");

    // No catch up, so nothing to schedule, until a period is picked.
    expect(input("catchUpPeriod")!.value).toBe("none");
    expect(screen.queryByRole("button", { name: "Schedulable" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Weekly" }));
    expect(input("catchUpPeriod")!.value).toBe(RecurringTaskPeriod.WEEKLY);
    expect(
      await screen.findByRole("button", { name: "Schedulable" }),
    ).toBeTruthy();
  });

  it("keeps the circles of a person in circles the viewer does not have", async () => {
    renderWithProviders(
      <PersonEditor
        person={aPerson("3", {
          catch_up_params: {
            period: RecurringTaskPeriod.MONTHLY,
          } as never,
        })}
        contact={GRACE}
        tags={[]}
        allTags={[]}
        allCircles={[FAMILY]}
        personCircles={[THEIR_FRIENDS]}
        circleRefIds={["7"]}
        maxCirclesPerPerson={3}
        inputsEnabled
        topLevelInfo={makeTopLevelInfo()}
      />,
    );

    expect(await screen.findByText("Their friends")).toBeTruthy();
    expect(screen.getByRole("combobox", { name: "Circles" })).toBeDisabled();
    expect(input("circleRefIds")!.value).toBe("7");
    expect(screen.getByRole("button", { name: "Schedulable" })).toBeTruthy();
  });

  it("changes nothing when inputs are off", async () => {
    renderWithProviders(
      <PersonEditor
        person={aPerson("3")}
        contact={GRACE}
        tags={[]}
        allTags={[]}
        allCircles={[FAMILY]}
        personCircles={[]}
        circleRefIds={[]}
        maxCirclesPerPerson={3}
        inputsEnabled={false}
        topLevelInfo={makeTopLevelInfo()}
      />,
    );

    await screen.findByText("Catch Up");
    expect(input("name")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Weekly" })).toBeDisabled();
  });
});
