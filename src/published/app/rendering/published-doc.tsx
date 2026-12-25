import type { ComponentProps } from "react";
import type { Doc, Note, Tag } from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { Stack } from "@mui/material";
import { DocEditor } from "@jupiter/core/apps/docs/component/editor";
import { entityLinkStd } from "@jupiter/core/common/entity-link";
import { EntityLocationMapSection } from "@jupiter/core/common/sub/locations/component/entity-location-map-section";
import { LocationsEditor } from "@jupiter/core/common/sub/locations/component/locations-editor";
import { TagsEditor } from "@jupiter/core/common/sub/tags/component/tags-editor";
import { SectionCard } from "@jupiter/core/infra/component/section-card";

interface PublishedDocProps {
  doc: Doc;
  note: Note;
  tags: Array<Tag>;
  location: ComponentProps<typeof LocationsEditor>["linkedLocation"];
}

/** A published doc, to read only, whether shared alone or in its folder. */
export function PublishedDocView({
  doc,
  note,
  tags,
  location,
}: PublishedDocProps) {
  const owner = entityLinkStd(NamedEntityTag.DOC, doc.ref_id);
  return (
    <>
      <SectionCard title="Doc">
        <DocEditor
          initialDoc={doc}
          initialNote={note}
          inputsEnabled={false}
          parentDirRefId={doc.parent_dir_ref_id}
          rightOfName={
            <Stack
              direction="row"
              spacing={1}
              sx={{ minWidth: 0, width: "100%" }}
            >
              <TagsEditor
                name="tags"
                allTags={tags}
                defaultValue={tags.map((tag) => tag.ref_id)}
                inputsEnabled={false}
                owner={owner}
              />
              <LocationsEditor
                name="locations"
                aloneOnLine
                linkedLocation={location}
                inputsEnabled={false}
                owner={owner}
              />
            </Stack>
          }
        />
      </SectionCard>
      <EntityLocationMapSection location={location} />
    </>
  );
}
