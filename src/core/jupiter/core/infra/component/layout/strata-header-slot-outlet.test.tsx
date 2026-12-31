import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StrataBarContext } from "#/core/infra/component/layout/strata-bar-context";
import {
  strataHeaderLeadKey,
  useStrataHeaderSlot,
} from "#/core/infra/component/layout/strata-header-slot";
import { StrataHeaderSlotOutlet } from "#/core/infra/component/layout/strata-header-slot-outlet";

function Reads(props: { columnKey: string }) {
  const slot = useStrataHeaderSlot(props.columnKey);
  return (
    <p>
      {props.columnKey}:{" "}
      {slot === null
        ? "none"
        : `${slot.element.dataset.strataHeaderSlot} folds ${slot.bar?.folded}`}
    </p>
  );
}

describe("StrataHeaderSlotOutlet", () => {
  it("says where a column's header has room, and what its bar folds", () => {
    const { rerender } = render(
      <>
        <StrataBarContext.Provider value={{ folded: 2 }}>
          <StrataHeaderSlotOutlet columnKey="habits" />
          <StrataHeaderSlotOutlet columnKey="habits" lead />
        </StrataBarContext.Provider>
        <Reads columnKey="habits" />
        <Reads columnKey={strataHeaderLeadKey("habits")} />
      </>,
    );

    expect(screen.getByText("habits: habits folds 2")).toBeTruthy();
    expect(screen.getByText("habits#lead: habits#lead folds 2")).toBeTruthy();

    rerender(
      <>
        <Reads columnKey="habits" />
        <Reads columnKey={strataHeaderLeadKey("habits")} />
      </>,
    );
    expect(screen.getByText("habits: none")).toBeTruthy();
    expect(screen.getByText("habits#lead: none")).toBeTruthy();
  });
});
