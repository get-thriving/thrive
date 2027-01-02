import type { EntityId, Tag } from "@jupiter/webapi-client";
import {
  Autocomplete,
  Box,
  Checkbox,
  TextField,
  useTheme,
} from "@mui/material";
import { useFetcher } from "react-router";
import type { ReactNode } from "react";
import { useContext, useMemo, useState } from "react";

import {
  entityLinkAutocompleteSx,
  entityLinkSelectRootSx,
  renderLimitedAutocompleteTags,
} from "#/core/common/component/autocomplete";
import { entityOwnedByCurrentUser } from "#/core/common/sub/access/access-level";
import type { SomeErrorNoData } from "#/core/infra/action-result";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { useAutoSave } from "#/core/infra/component/use-auto-save";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

interface Props {
  name: string;
  allTags: Array<Tag>;
  /** Tags already linked to the entity (may belong to another workspace). */
  linkedTags?: Array<Tag>;
  defaultValue: Array<EntityId>;
  inputsEnabled: boolean;
  /** Owner of the entity whose tags are edited; blocks edit when shared. */
  entityOwnerRefId?: string;
  /** Canonical std entity link for the entity whose tags are edited. */
  owner: string;
  label?: ReactNode;
  aloneOnLine?: boolean;
}

export function TagsEditor({
  name,
  allTags,
  linkedTags = [],
  defaultValue,
  inputsEnabled,
  entityOwnerRefId,
  owner,
  label,
  aloneOnLine = false,
}: Props) {
  const cardActionFetcher = useFetcher<SomeErrorNoData>();
  const theme = useTheme();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const editable =
    inputsEnabled &&
    entityOwnedByCurrentUser(entityOwnerRefId, topLevelInfo.user.ref_id);

  const knownTags = useMemo(() => {
    const byRefId = new Map<string, Tag>();
    for (const tag of allTags) {
      byRefId.set(tag.ref_id, tag);
    }
    for (const tag of linkedTags) {
      byRefId.set(tag.ref_id, tag);
    }
    return Array.from(byRefId.values());
  }, [allTags, linkedTags]);

  const allTagsAsOptions = useMemo(
    () => knownTags.map((tag) => tag.name),
    [knownTags],
  );

  const tagsByRefId: { [tag: string]: Tag } = useMemo(() => {
    const result: { [tag: string]: Tag } = {};
    for (const tag of knownTags) {
      result[tag.ref_id] = tag;
    }
    return result;
  }, [knownTags]);

  const initialDefaultValue = useMemo(() => {
    return defaultValue
      .map((tid) => tagsByRefId[tid]?.name)
      .filter((t): t is string => Boolean(t));
  }, [defaultValue, tagsByRefId]);

  const [tagsHiddenValue, setTagsHiddenValue] = useState(
    initialDefaultValue.join(","),
  );
  const autoSave = useAutoSave(cardActionFetcher.state, () => {
    return cardActionFetcher.submit(
      {
        owner,
        tags: tagsHiddenValue,
      },
      {
        method: "post",
        action: "/app/workspace/core/tags/upsert-tags",
      },
    );
  });

  return (
    <Box sx={entityLinkSelectRootSx}>
      <GlobalError actionResult={cardActionFetcher.data} />
      <FieldError
        actionResult={cardActionFetcher.data}
        fieldName="/tag_names"
      />
      {autoSave.saving && (
        <Box
          sx={{
            position: "absolute",
            top: "0rem",
            right: "0rem",
            color: theme.palette.text.disabled,
            zIndex: 1,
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
            zIndex: 1,
          }}
        >
          Saved!
        </Box>
      )}
      <Autocomplete
        disablePortal
        multiple
        filterSelectedOptions
        freeSolo
        onChange={(_event, newValue) => {
          if (!editable) {
            return;
          }
          setTagsHiddenValue(newValue.join(","));
          autoSave.changed();
        }}
        options={allTagsAsOptions}
        readOnly={!editable}
        disableCloseOnSelect
        defaultValue={initialDefaultValue}
        renderValue={renderLimitedAutocompleteTags<string>()}
        renderOption={(props, option, { selected }) => (
          <li {...props}>
            <Checkbox
              style={{ marginRight: 8, padding: 0 }}
              checked={selected}
              tabIndex={-1}
              disableRipple
            />
            {option}
          </li>
        )}
        renderInput={(params) => (
          <TextField {...params} label={label ?? "Tags"} />
        )}
        sx={entityLinkAutocompleteSx(aloneOnLine)}
      />
      <input name={name} type="hidden" value={tagsHiddenValue} />
    </Box>
  );
}
