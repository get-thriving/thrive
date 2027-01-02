import type { Note } from "@jupiter/webapi-client";
import { Box, useTheme } from "@mui/material";
import { useFetcher } from "react-router";
import { Buffer } from "buffer-polyfill";
import type { ComponentType } from "react";
import { Suspense, lazy, useState } from "react";

import type { OneOfNoteContentBlock } from "#/core/common/sub/notes/root";
import { ClientOnly } from "#/core/infra/component/client-only";
import type { SomeErrorNoData } from "#/core/infra/action-result";
import type { BlockEditorProps } from "#/core/infra/component/block-editor";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { useAutoSave } from "#/core/infra/component/use-auto-save";

const BlockEditor = lazy(() =>
  import("#/core/infra/component/block-editor.js").then((module) => ({
    default: module.default as unknown as ComponentType<BlockEditorProps>,
  })),
);

interface EntityNoteEditorProps {
  autofocus?: boolean;
  initialNote: Note;
  inputsEnabled: boolean;
}

export function EntityNoteEditor({
  initialNote,
  inputsEnabled,
}: EntityNoteEditorProps) {
  const cardActionFetcher = useFetcher<SomeErrorNoData>();
  const theme = useTheme();

  const [noteContent, setNoteContent] = useState<Array<OneOfNoteContentBlock>>(
    initialNote.content,
  );

  const autoSave = useAutoSave(cardActionFetcher.state, () => {
    const base64Content = Buffer.from(
      JSON.stringify(noteContent),
      "utf-8",
    ).toString("base64");
    return cardActionFetcher.submit(
      {
        id: initialNote.ref_id,
        content: base64Content,
      },
      {
        method: "post",
        action: "/app/workspace/core/notes/update",
      },
    );
  });

  return (
    <Box sx={{ position: "relative" }}>
      <GlobalError actionResult={cardActionFetcher.data} />
      <FieldError actionResult={cardActionFetcher.data} fieldName="/content" />
      {autoSave.saving && (
        <Box
          sx={{
            position: "absolute",
            top: "0rem",
            right: "0rem",
            color: theme.palette.text.disabled,
          }}
        >
          Saving...
        </Box>
      )}
      {autoSave.saved && (
        <Box
          sx={{
            position: "absolute",
            top: "0rem",
            right: "0rem",
            color: theme.palette.text.disabled,
          }}
        >
          Saved!
        </Box>
      )}

      <ClientOnly fallback={<div>Loading... </div>}>
        {() => (
          <Suspense fallback={<div>Loading...</div>}>
            <Box id="entity-block-editor">
              <BlockEditor
                key={`entity-note-editor-${initialNote.ref_id}`}
                editorSlug={`entity-note-editor-${initialNote.ref_id}`}
                autofocus={false}
                initialContent={noteContent}
                inputsEnabled={inputsEnabled && !initialNote.archived}
                onChange={(c) => {
                  setNoteContent(c);
                  autoSave.changed();
                }}
              />
            </Box>
          </Suspense>
        )}
      </ClientOnly>
    </Box>
  );
}
