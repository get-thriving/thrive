import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  type LocationOption,
  LocationOptionRow,
  LocationsEditorFrame,
  optionKey,
  optionLabel,
  useLocationsLinkEditor,
} from "#/core/common/sub/locations/component/locations-editor-common";
import {
  GYM,
  HOME,
  locationRoutes,
  PARK,
} from "#/core/common/sub/locations/testing/location-routes";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";

const HOME_OPTION: LocationOption = { kind: "existing", location: HOME };
const GYM_OPTION: LocationOption = { kind: "existing", location: GYM };
const PARK_OPTION: LocationOption = { kind: "candidate", candidate: PARK };

describe("location options", () => {
  it("are keyed and named by the place they are", () => {
    expect(optionKey(HOME_OPTION)).toBe("existing:1");
    expect(optionKey(PARK_OPTION)).toBe("candidate:google-maps:g-park");
    expect(
      optionKey({
        kind: "candidate",
        candidate: { ...PARK, source_id: null },
      }),
    ).toBe("candidate:google-maps:Central Park");
    expect(optionLabel(HOME_OPTION)).toBe("Home");
    expect(optionLabel(PARK_OPTION)).toBe("Central Park");
  });
});

describe("LocationOptionRow", () => {
  it("shows the name and the address, ticked when chosen", async () => {
    renderWithProviders(
      <>
        <LocationOptionRow option={HOME_OPTION} selected showCheckbox />
        <LocationOptionRow
          option={PARK_OPTION}
          selected={false}
          showCheckbox={false}
        />
      </>,
    );

    expect(await screen.findByText("1 Main St")).toBeTruthy();
    expect(screen.getByText("5th Ave")).toBeTruthy();
    expect(screen.getAllByRole("checkbox")).toHaveLength(1);
    expect(screen.getByRole("checkbox")).toBeChecked();
  });
});

describe("LocationsEditorFrame", () => {
  it("says when it saves, shows what went wrong, and sends the places", async () => {
    renderWithProviders(
      <LocationsEditorFrame
        actionResult={aFieldError("/locations_ref_ids", "No such place")}
        isActing
        hasActed={false}
        name="locations"
        locationsHiddenValue="1,2"
      >
        <p>editor</p>
      </LocationsEditorFrame>,
    );

    expect(await screen.findByText("Saving...")).toBeTruthy();
    expect(screen.getByText("No such place")).toBeTruthy();
    expect(
      document.querySelector<HTMLInputElement>("input[name='locations']")!
        .value,
    ).toBe("1,2");
  });
});

function Harness(props: {
  owner?: string;
  allowMultiple: boolean;
  entityOwnerRefId?: string;
}) {
  const editor = useLocationsLinkEditor({
    owner: props.owner,
    linkedLocations: [HOME],
    defaultValue: ["1"],
    inputsEnabled: true,
    entityOwnerRefId: props.entityOwnerRefId,
    allowMultiple: props.allowMultiple,
  });
  const selected = editor.selectedOptions;
  return (
    <>
      <p>value {editor.locationsHiddenValue || "none"}</p>
      <p>input {editor.inputValue || "empty"}</p>
      <p>{editor.isActing ? "saving" : editor.hasActed ? "saved" : "still"}</p>
      <button
        onClick={() =>
          editor.applySelection(
            props.allowMultiple ? [...selected, GYM_OPTION] : [GYM_OPTION],
            "selectOption",
          )
        }
      >
        gym
      </button>
      <button
        onClick={() =>
          editor.applySelection([...selected, PARK_OPTION], "selectOption")
        }
      >
        park
      </button>
      <button onClick={() => editor.applySelection([], "clear")}>clear</button>
      <button
        onClick={() =>
          editor.applySelection(
            selected.filter((option) => option.location.ref_id !== "1"),
            "removeOption",
            HOME_OPTION,
          )
        }
      >
        drop home
      </button>
    </>
  );
}

describe("useLocationsLinkEditor", () => {
  it("links each change, one at a time, and says saved once the last is back", async () => {
    const server = locationRoutes();
    const { user } = renderWithProviders(
      <Harness owner="Habit:std:3" allowMultiple />,
      { routes: server.routes },
    );

    await user.click(await screen.findByRole("button", { name: "gym" }));
    expect(screen.getByText("value 1,2")).toBeTruthy();
    await waitFor(() =>
      expect(server.saves).toEqual([
        { owner: "Habit:std:3", locations: "1,2" },
      ]),
    );
    expect(screen.getByText("saving")).toBeTruthy();

    await user.click(screen.getByRole("button", { name: "drop home" }));
    expect(screen.getByText("value 2")).toBeTruthy();
    expect(server.saves).toHaveLength(1);

    server.release();
    await waitFor(() => expect(server.saves).toHaveLength(2));
    expect(server.saves[1].locations).toBe("2");
    expect(screen.getByText("saving")).toBeTruthy();
    server.release();
    expect(await screen.findByText("saved")).toBeTruthy();

    await user.click(screen.getByRole("button", { name: "clear" }));
    await waitFor(() => expect(server.saves).toHaveLength(3));
    expect(server.saves[2].locations).toBe("");
  });

  it("makes a place off the map, then links it", async () => {
    const server = locationRoutes();
    const { user } = renderWithProviders(
      <Harness owner="Habit:std:3" allowMultiple />,
      { routes: server.routes },
    );

    await user.click(await screen.findByRole("button", { name: "park" }));
    expect(await screen.findByText("value 1,7")).toBeTruthy();
    expect(server.fromCandidate).toEqual([
      {
        path: "upsert-from-candidate",
        form: {
          owner: "Habit:std:3",
          name: "Central Park",
          addressLine: "5th Ave",
          country: "",
          latitude: "",
          longitude: "",
        },
      },
    ]);
    await waitFor(() =>
      expect(server.saves).toEqual([
        { owner: "Habit:std:3", locations: "1,7" },
      ]),
    );
  });

  it("only remembers the pick for an entity yet to be made", async () => {
    const server = locationRoutes();
    const { user } = renderWithProviders(<Harness allowMultiple={false} />, {
      routes: server.routes,
    });

    expect(await screen.findByText("input Home")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "gym" }));
    expect(screen.getByText("value 2")).toBeTruthy();
    expect(screen.getByText("input Gym")).toBeTruthy();

    await user.click(screen.getByRole("button", { name: "park" }));
    expect(await screen.findByText("value 7")).toBeTruthy();
    expect(server.fromCandidate[0].path).toBe("create-from-candidate");
    expect(server.fromCandidate[0].form.owner).toBeUndefined();
    expect(await screen.findByText("still")).toBeTruthy();
    expect(server.saves).toEqual([]);
  });

  it("changes nothing on an entity another user owns", async () => {
    const server = locationRoutes();
    const { user } = renderWithProviders(
      <Harness owner="Habit:std:3" allowMultiple entityOwnerRefId="9" />,
      { routes: server.routes },
    );

    await user.click(await screen.findByRole("button", { name: "gym" }));
    expect(screen.getByText("value 1")).toBeTruthy();
    expect(server.saves).toEqual([]);
  });
});
