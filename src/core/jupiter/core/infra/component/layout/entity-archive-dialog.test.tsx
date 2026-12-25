import { fireEvent, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { EntityArchiveDialog } from "#/core/infra/component/layout/entity-archive-dialog";
import { renderWithProviders } from "#/core/testing/render";

function Panel(props: {
  archived: boolean;
  confirmDisabled?: boolean;
  onSubmit: (intent: string) => void;
  onClose?: () => void;
}) {
  const [open, setOpen] = useState(true);
  return (
    <>
      <form
        id="leaf-form"
        onSubmit={(event) => {
          event.preventDefault();
          const submitter = (event.nativeEvent as SubmitEvent)
            .submitter as HTMLButtonElement;
          props.onSubmit(submitter.value);
        }}
      />
      <EntityArchiveDialog
        open={open}
        onClose={() => {
          setOpen(false);
          props.onClose?.();
        }}
        archived={props.archived}
        confirmDisabled={props.confirmDisabled ?? false}
        idPrefix="leaf"
        formId="leaf-form"
      />
    </>
  );
}

describe("EntityArchiveDialog", () => {
  it("asks whether to archive, and submits the panel's form to", async () => {
    const onSubmit = vi.fn();
    const { user } = renderWithProviders(
      <Panel archived={false} onSubmit={onSubmit} />,
    );

    expect(
      await screen.findByText("Are you sure you want to archive this entity?"),
    ).toBeTruthy();
    const yes = screen.getByRole("button", { name: /Yes/u });
    expect(yes.id).toBe("leaf-entity-archive-confirm");
    await user.click(yes);
    expect(onSubmit).toHaveBeenCalledWith("archive");
  });

  it("asks whether to remove for good an entity archived already, with y", async () => {
    const onSubmit = vi.fn();
    renderWithProviders(<Panel archived onSubmit={onSubmit} />);

    expect(
      await screen.findByText(
        "Are you sure you want to remove this entity? This action cannot be undone.",
      ),
    ).toBeTruthy();
    fireEvent.keyDown(window, { key: "Y" });
    expect(onSubmit).toHaveBeenCalledWith("remove");
  });

  it("says no with n, and ignores keys held with a modifier", async () => {
    const onClose = vi.fn();
    const onSubmit = vi.fn();
    renderWithProviders(
      <Panel archived={false} onSubmit={onSubmit} onClose={onClose} />,
    );

    await screen.findByText(/archive this entity/u);
    fireEvent.keyDown(window, { key: "y", ctrlKey: true });
    fireEvent.keyDown(window, { key: "n", metaKey: true });
    expect(onSubmit).not.toHaveBeenCalled();
    expect(onClose).not.toHaveBeenCalled();

    fireEvent.keyDown(window, { key: "n" });
    expect(onClose).toHaveBeenCalledOnce();
  });

  it("does nothing on y while it may not", async () => {
    const onSubmit = vi.fn();
    renderWithProviders(
      <Panel archived={false} confirmDisabled onSubmit={onSubmit} />,
    );

    expect(await screen.findByRole("button", { name: /Yes/u })).toBeDisabled();
    fireEvent.keyDown(window, { key: "y" });
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("keeps asking what it was opened with while it closes", async () => {
    function Archiving() {
      const [archived, setArchived] = useState(false);
      const [open, setOpen] = useState(true);
      return (
        <>
          <button
            onClick={() => {
              setArchived(true);
              setOpen(false);
            }}
          >
            archived
          </button>
          <EntityArchiveDialog
            open={open}
            onClose={() => setOpen(false)}
            archived={archived}
            confirmDisabled={false}
            idPrefix="leaf"
            formId="leaf-form"
          />
        </>
      );
    }
    renderWithProviders(<Archiving />);

    await screen.findByText(/archive this entity/u);
    fireEvent.click(screen.getByText("archived"));
    expect(screen.getByText(/archive this entity/u)).toBeTruthy();
    expect(screen.queryByText(/remove this entity/u)).toBeNull();
  });

  it("asks about the entity as it is when it opens again", async () => {
    function Reopening() {
      const [archived, setArchived] = useState(false);
      const [open, setOpen] = useState(true);
      return (
        <>
          <button onClick={() => setArchived(true)}>archived</button>
          <button onClick={() => setOpen(!open)}>toggle</button>
          <EntityArchiveDialog
            open={open}
            onClose={() => setOpen(false)}
            archived={archived}
            confirmDisabled={false}
            idPrefix="leaf"
            formId="leaf-form"
          />
        </>
      );
    }
    renderWithProviders(<Reopening />);

    await screen.findByText(/archive this entity/u);
    fireEvent.click(screen.getByText("archived"));
    // Archived while it is open: it still asks what it was opened with.
    expect(screen.getByText(/archive this entity/u)).toBeTruthy();

    fireEvent.click(screen.getByText("toggle"));
    fireEvent.click(screen.getByText("toggle"));
    expect(await screen.findByText(/remove this entity/u)).toBeTruthy();
  });
});
