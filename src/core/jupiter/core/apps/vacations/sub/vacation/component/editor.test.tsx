import type { Contact, Tag } from "@jupiter/webapi-client";
import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  VacationEditor,
  vacationDatesProblem,
} from "#/core/apps/vacations/sub/vacation/component/editor";
import { aVacation } from "#/core/apps/vacations/testing/vacation";
import { HOME } from "#/core/common/sub/locations/testing/location-routes";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

const PATH = "/app/workspace/apps/vacations/vacation/3";
const HEALTH = { ref_id: "9", name: "Health" } as Tag;
const GRACE = { ref_id: "5", name: "Grace" } as Contact;

function input(name: string): HTMLInputElement {
  return document.querySelector<HTMLInputElement>(`input[name='${name}']`)!;
}

function show(inputsEnabled: boolean) {
  const posts = recordPosts({ theType: "no-error-no-data" });
  const rendered = renderWithProviders(
    <VacationEditor
      action={PATH}
      vacation={aVacation("3")}
      tags={[HEALTH]}
      contacts={[GRACE]}
      locations={[HOME]}
      allTags={[HEALTH]}
      allContacts={[GRACE]}
      inputsEnabled={inputsEnabled}
    />,
    { path: PATH, action: posts.action },
  );
  return { ...rendered, posts };
}

describe("vacationDatesProblem", () => {
  it.each([
    ["2026-07-01", "2026-07-08", null],
    ["2026-07-08", "2026-07-08", null],
    ["2026-07-09", "2026-07-08", "The start is after the end"],
    ["", "2026-07-08", "A vacation needs a start and an end"],
  ])("finds %s to %s %o", (startDate, endDate, problem) => {
    expect(vacationDatesProblem({ startDate, endDate } as never)).toBe(problem);
  });
});

describe("VacationEditor", () => {
  it("shows a vacation's name, days, and what it is linked to, with no Save", async () => {
    show(true);

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "By the sea",
    );
    expect(input("startDate").value).toBe("2026-07-01");
    expect(input("endDate").value).toBe("2026-07-08");
    expect(input("tags").value).toBe("Health");
    expect(input("contacts_names").value).toBe("Grace");
    expect(input("locations").value).toBe("1");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
  });

  it("saves the name as its row", async () => {
    const { user, posts } = show(true);

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "Mountains{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Mountains" });
  });

  it("saves the start and the end together", async () => {
    const { posts } = show(true);

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(input("endDate"), { target: { value: "2026-07-10" } });

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "dates",
        startDate: "2026-07-01",
        endDate: "2026-07-10",
      });
  });

  it("holds days that end before they start", async () => {
    const { posts } = show(true);

    await screen.findByRole("textbox", { name: "Name" });
    fireEvent.change(input("startDate"), { target: { value: "2026-07-20" } });

    expect(await screen.findByText(/The start is after the end/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("changes nothing when inputs are off", async () => {
    show(false);

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(input("startDate")).toBeDisabled();
    expect(input("endDate")).toBeDisabled();
  });
});
