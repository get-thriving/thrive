import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import {
  IntentInterceptorProvider,
  useInterceptedSubmit,
} from "#/core/infra/component/intent-interceptor";

function TheForm(props: { onSubmitted: () => void }) {
  const onSubmit = useInterceptedSubmit();
  return (
    <form
      onSubmit={(event) => {
        onSubmit(event);
        if (!event.defaultPrevented) {
          event.preventDefault();
          props.onSubmitted();
        }
      }}
    >
      <input name="name" defaultValue="Walk" readOnly />
      <button type="submit" name="intent" value="archive">
        Archive
      </button>
      <button type="submit" name="intent" value="update">
        Save
      </button>
      <button type="submit">Plain</button>
    </form>
  );
}

describe("the intent interceptor", () => {
  it("runs a view's handler for its intents, and submits the others", async () => {
    const archive = vi.fn();
    const update = vi.fn();
    const onSubmitted = vi.fn();
    render(
      <IntentInterceptorProvider handlers={{ archive }}>
        <IntentInterceptorProvider handlers={{ update }}>
          <TheForm onSubmitted={onSubmitted} />
        </IntentInterceptorProvider>
      </IntentInterceptorProvider>,
    );
    const user = userEvent.setup();

    await user.click(screen.getByRole("button", { name: "Archive" }));
    expect(archive).toHaveBeenCalledOnce();
    const data = archive.mock.calls[0][0] as FormData;
    expect(data.get("name")).toBe("Walk");
    expect(data.get("intent")).toBe("archive");

    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(update).toHaveBeenCalledOnce();
    expect(onSubmitted).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: "Plain" }));
    expect(onSubmitted).toHaveBeenCalledOnce();
  });

  it("submits every intent where no view takes any", async () => {
    const onSubmitted = vi.fn();
    render(<TheForm onSubmitted={onSubmitted} />);

    await userEvent
      .setup()
      .click(screen.getByRole("button", { name: "Archive" }));
    expect(onSubmitted).toHaveBeenCalledOnce();
  });
});
