import type { Note, Tag, Timestamp, UserLight } from "@jupiter/webapi-client";
import { Box, Typography } from "@mui/material";
import { styled } from "@mui/material/styles";
import type { ReactNode } from "react";
import { useContext } from "react";

import type { DocsSortable } from "#/core/apps/docs/docs-sort-order";
import { EntityNameOneLineComponent } from "#/core/common/component/entity-name";
import { TimeDiffTag } from "#/core/common/component/time-diff-tag";
import {
  DEFAULT_NOTE_CONTENT_PREVIEW_MAX_CHARS,
  noteContentPreviewPlainText,
} from "#/core/common/sub/notes/note-content-plain-text";
import { TagTag } from "#/core/common/sub/tags/component/tag-tag";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { UserLightChip } from "#/core/users/components/user-light-chip";

interface DocsRowProps {
  entityId: string;
  to: string;
  item: DocsSortable;
  isDir?: boolean;
  // Whose it is, for the list of a user's own folders; left out where all are
  // one owner's, as in a published folder.
  owner?: UserLight;
  tags: Array<Tag>;
  // A doc's note, whose start shows under its name.
  note?: Note | null;
}

/**
 * A folder or a doc in a folder's list: its name, its tags (beside it, or
 * under it on a small screen), when it last changed and, for a doc, how it
 * starts.
 */
export function DocsRow(props: DocsRowProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const compact = !useBigScreen();
  const preview = noteContentPreviewPlainText(
    props.note,
    DEFAULT_NOTE_CONTENT_PREVIEW_MAX_CHARS,
  );
  const name = <EntityNameOneLineComponent name={props.item.name} />;
  return (
    <EntityCard entityId={props.entityId}>
      {props.owner && (
        <UserLightChip
          user={props.owner}
          currentUserRefId={topLevelInfo.user.ref_id}
        />
      )}
      <EntityLink to={props.to} singleLine>
        <DocCardRoot>
          <DocCardTitleRow>
            <DocCardTitleSlot>
              <DocCardTitleTextWrap>
                {props.isDir ? (
                  <DirTitleWithGlyph glyph="📁">{name}</DirTitleWithGlyph>
                ) : (
                  name
                )}
              </DocCardTitleTextWrap>
            </DocCardTitleSlot>
            {!compact &&
              props.tags.map((tag) => (
                <DocCardTitleAffix key={tag.ref_id}>
                  <TagTag tag={tag} />
                </DocCardTitleAffix>
              ))}
            <DocCardTitleAffix>
              <TimeDiffTag
                today={topLevelInfo.today}
                labelPrefix="Last modified"
                collectionTime={props.item.last_modified_time as Timestamp}
                compact={compact}
              />
            </DocCardTitleAffix>
          </DocCardTitleRow>
          {compact && props.tags.length > 0 && (
            <DocCardTagsRow>
              {props.tags.map((tag) => (
                <TagTag key={tag.ref_id} tag={tag} />
              ))}
            </DocCardTagsRow>
          )}
          {preview && (
            <DocCardPreview variant="body2">{preview}</DocCardPreview>
          )}
        </DocCardRoot>
      </EntityLink>
    </EntityCard>
  );
}

interface DocsLinkRowProps {
  entityId: string;
  to: string;
  label: string;
  glyph?: ReactNode;
}

/** A row of the list that leads elsewhere: up a folder, or to the user's own. */
export function DocsLinkRow(props: DocsLinkRowProps) {
  const label = (
    <Typography variant="body1" component="span">
      {props.label}
    </Typography>
  );
  return (
    <EntityCard entityId={props.entityId}>
      <EntityLink to={props.to} singleLine>
        <DocCardRoot>
          <DocCardTitleRow>
            <DocCardTitleSlot>
              {props.glyph ? (
                <DirTitleWithGlyph glyph={props.glyph}>
                  {label}
                </DirTitleWithGlyph>
              ) : (
                label
              )}
            </DocCardTitleSlot>
          </DocCardTitleRow>
        </DocCardRoot>
      </EntityLink>
    </EntityCard>
  );
}

function DirTitleWithGlyph(props: { glyph: ReactNode; children: ReactNode }) {
  return (
    <DirTitleWithFolderGlyph>
      <DirFolderGlyph aria-hidden>{props.glyph}</DirFolderGlyph>
      {props.children}
    </DirTitleWithFolderGlyph>
  );
}

const DocCardRoot = styled(Box)(({ theme }) => ({
  display: "flex",
  flexDirection: "column",
  alignItems: "stretch",
  flexGrow: 1,
  flexBasis: 0,
  minWidth: 0,
  maxWidth: "100%",
  width: "100%",
  gap: theme.spacing(0.75),
}));

const DocCardTitleRow = styled(Box)(({ theme }) => ({
  display: "flex",
  flexDirection: "row",
  flexWrap: "nowrap",
  alignItems: "center",
  gap: theme.spacing(0.5),
  width: "100%",
  maxWidth: "100%",
  minWidth: 0,
  overflow: "hidden",
}));

const DocCardTitleSlot = styled(Box)({
  flex: "1 1 0%",
  flexBasis: 0,
  minWidth: 0,
  maxWidth: "100%",
  overflow: "hidden",
});

const DocCardTitleTextWrap = styled(Box)({
  display: "block",
  minWidth: 0,
  maxWidth: "100%",
  overflow: "hidden",
  "& .MuiTypography-root": {
    width: "100%",
  },
});

const DirTitleWithFolderGlyph = styled(Box)(({ theme }) => ({
  display: "flex",
  flexDirection: "row",
  alignItems: "center",
  gap: theme.spacing(0.5),
  minWidth: 0,
  maxWidth: "100%",
  overflow: "hidden",
  "& .MuiTypography-root": {
    width: "100%",
  },
}));

const DirFolderGlyph = styled(Box)({
  flexShrink: 0,
  lineHeight: 1,
});

const DocCardTitleAffix = styled(Box)({
  flexShrink: 0,
});

const DocCardTagsRow = styled(Box)(({ theme }) => ({
  display: "flex",
  flexWrap: "wrap",
  alignItems: "center",
  gap: theme.spacing(0.5),
  width: "100%",
}));

const DocCardPreview = styled(Typography)(({ theme }) => ({
  fontSize: "0.8rem",
  lineHeight: 1.35,
  display: "-webkit-box",
  WebkitLineClamp: 2,
  WebkitBoxOrient: "vertical",
  overflow: "hidden",
  width: "100%",
  color: theme.palette.text.secondary,
}));
