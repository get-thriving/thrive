import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Autocomplete, TextField } from "@mui/material";

import { renderLimitedAutocompleteTags } from "#/core/common/component/autocomplete/limited-tags";
import { renderWithProviders } from "#/core/testing/render";

function Picker(props: { value: Array<{ name: string }> }) {
  return (
    <Autocomplete
      multiple
      options={props.value}
      value={props.value}
      getOptionLabel={(option) => option.name}
      renderValue={renderLimitedAutocompleteTags((option) => option.name)}
      renderInput={(params) => <TextField {...params} label="Tags" />}
    />
  );
}

describe("renderLimitedAutocompleteTags", () => {
  it("shows the first chosen, and counts the rest", async () => {
    renderWithProviders(
      <Picker
        value={[{ name: "health" }, { name: "work" }, { name: "home" }]}
      />,
    );

    expect(await screen.findByText("health")).toBeTruthy();
    expect(screen.queryByText("work")).toBeNull();
    expect(screen.getByText("+2")).toBeTruthy();
  });

  it("shows nothing when nothing is chosen", async () => {
    renderWithProviders(<Picker value={[]} />);

    await screen.findByRole("combobox", { name: "Tags" });
    expect(document.querySelector(".MuiChip-root")).toBeNull();
  });
});
