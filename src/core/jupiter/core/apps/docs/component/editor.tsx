import type { Doc, DocCreateResult, Note } from "@jupiter/webapi-client";
import { Box, TextField } from "@mui/material";
import { useFetcher } from "react-router";
import { Buffer } from "buffer-polyfill";
import type { ComponentType, ReactNode } from "react";
import { Suspense, lazy, useEffect, useState } from "react";

import type { OneOfNoteContentBlock } from "#/core/common/sub/notes/root";
import { ClientOnly } from "#/core/infra/component/client-only";
import {
  NoErrorSomeData,
  SomeErrorNoData,
  isNoErrorSomeData,
} from "#/core/infra/action-result";
import type { BlockEditorProps } from "#/core/infra/component/block-editor";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { useAutoSave } from "#/core/infra/component/use-auto-save";
import { useIdempotencyKey } from "#/core/infra/component/use-idempotency";

const BlockEditor = lazy(() =>
  import("#/core/infra/component/block-editor.js").then((module) => ({
    default: module.default as unknown as ComponentType<BlockEditorProps>,
  })),
);

interface DocEditorProps {
  initialDoc?: Doc;
  initialNote?: Note;
  inputsEnabled: boolean;
  rightOfName?: ReactNode;
  /** Parent folder ref for create flow; mirrors doc placement when editing an existing doc. */
  parentDirRefId: string;
}

export function DocEditor({
  initialDoc,
  initialNote,
  inputsEnabled,
  rightOfName,
  parentDirRefId,
}: DocEditorProps) {
  const cardActionFetcher = useFetcher<
    SomeErrorNoData | NoErrorSomeData<DocCreateResult>
  >();

  const [docId, setDocId] = useState(initialDoc ? initialDoc.ref_id : null);
  const [noteId, setNoteId] = useState(initialNote ? initialNote.ref_id : null);
  const [noteName, setNoteName] = useState<string>(
    initialDoc ? initialDoc.name : "",
  );
  const [noteContent, setNoteContent] = useState<Array<OneOfNoteContentBlock>>(
    initialNote ? initialNote.content : [],
  );

  const { key, clear } = useIdempotencyKey("idempotency/doc-editor");

  // The first save makes the doc; the ones after it update that doc. A change
  // made while the doc is being made waits for it, so it is never made twice.
  const autoSave = useAutoSave(cardActionFetcher.state, () => {
    const base64Content = Buffer.from(
      JSON.stringify(noteContent),
      "utf-8",
    ).toString("base64");
    if (docId && noteId) {
      return cardActionFetcher.submit(
        {
          docId: docId,
          noteId: noteId,
          name: noteName || "Untitled",
          content: base64Content,
        },
        {
          method: "post",
          action: "/app/workspace/apps/docs/update-action",
        },
      );
    } else {
      return cardActionFetcher.submit(
        {
          idempotencyKey: key,
          name: noteName || "Untitled",
          parentDirRefId,
          content: base64Content,
        },
        {
          method: "post",
          action: "/app/workspace/apps/docs/create-action",
        },
      );
    }
  });

  // Only the create's answer names a new doc: an update's names nothing. The
  // ids are in before the save waiting on the create is sent.
  const createdDoc =
    cardActionFetcher.data !== undefined &&
    isNoErrorSomeData(cardActionFetcher.data)
      ? cardActionFetcher.data.data
      : null;
  useEffect(() => {
    if (createdDoc === null) {
      return;
    }
    setDocId(createdDoc.new_doc.ref_id);
    setNoteId(createdDoc.new_note.ref_id);
    clear();
  }, [createdDoc, clear]);

  return (
    <>
      <GlobalError actionResult={cardActionFetcher.data} />

      <Box sx={{ display: "flex", gap: 2, alignItems: "flex-end" }}>
        <TextField
          sx={{ flexGrow: 1 }}
          label="Name"
          name="name"
          variant="standard"
          disabled={!inputsEnabled}
          defaultValue={noteName}
          onChange={(e) => {
            setNoteName(e.target.value);
            autoSave.changed();
          }}
          slotProps={{
            input: {
              readOnly: !inputsEnabled,
            },
          }}
        />
        {rightOfName}
      </Box>
      <FieldError actionResult={cardActionFetcher.data} fieldName="/name" />
      <FieldError actionResult={cardActionFetcher.data} fieldName="/content" />

      <ClientOnly fallback={<div>Loading... </div>}>
        {() => (
          <Suspense fallback={<div>Loading...</div>}>
            <BlockEditor
              editorSlug={`doc-editor-${docId}-${noteId}`}
              autofocus={true}
              initialContent={noteContent}
              inputsEnabled={inputsEnabled}
              dataTestId="docs-doc-block-editor"
              onChange={(c) => {
                setNoteContent(c);
                autoSave.changed();
              }}
            />
          </Suspense>
        )}
      </ClientOnly>
    </>
  );
}
