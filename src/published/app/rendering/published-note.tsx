import type { Note } from "@jupiter/webapi-client";
import { Typography } from "@mui/material";
import { EntityNoteEditor } from "@jupiter/core/infra/component/entity-note-editor";
import { SectionCard } from "@jupiter/core/infra/component/section-card";

interface PublishedNoteProps {
  note: Note | null | undefined;
}

/** The note of a published entity, to read only, or that it has none. */
export function PublishedNote({ note }: PublishedNoteProps) {
  return (
    <SectionCard title="Note">
      {note ? (
        <EntityNoteEditor initialNote={note} inputsEnabled={false} />
      ) : (
        <Typography variant="body2" sx={{ color: "text.secondary" }}>
          No note.
        </Typography>
      )}
    </SectionCard>
  );
}
