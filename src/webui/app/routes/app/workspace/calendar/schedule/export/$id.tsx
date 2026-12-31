import { NamedEntityTag, Tag } from "@jupiter/webapi-client";
import {
  Box,
  Button,
  FormControl,
  InputAdornment,
  InputLabel,
  OutlinedInput,
  Stack,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { useContext, useState } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { EntityNoteEditor } from "@jupiter/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { InlineRowField } from "@jupiter/core/infra/component/inline-row";
import {
  InlineTextRow,
  needsText,
} from "@jupiter/core/infra/component/inline-text-row";
import { useInlineRow } from "@jupiter/core/infra/component/use-inline-row";
import { PUBLIC_SCHEDULE_EXPORT_PATH } from "@jupiter/core/infra/routes";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { ScheduleStreamMultiSelect } from "@jupiter/core/apps/schedule/component/multi-select";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { useBigScreen } from "@jupiter/core/infra/component/use-big-screen";
import { entityLinkStd } from "@jupiter/core/common/entity-link";
import { TagsEditor } from "@jupiter/core/common/sub/tags/component/tags-editor";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import {
  selectZod,
  fixSelectOutputEntityId,
} from "@jupiter/core/common/select-form";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { basicShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";

import { useServiceProperties } from "~/logic/config";

const ParamsSchema = z.object({
  id: z.string(),
});

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({
    row: z.literal("streams"),
    scheduleStreamRefIds: selectZod(z.string()),
  }),
]);

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("create-note"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Export"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const [response, allTags, streamsResponse] = await Promise.all([
      apiClient.schedule.scheduleExportLoad({
        ref_id: id,
        allow_archived: true,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.schedule.scheduleStreamFind({
        allow_archived: false,
        include_notes: false,
        include_tags: false,
      }),
    ]);

    return {
      scheduleExport: response.schedule_export,
      note: response.note,
      tags: response.tags as Array<Tag>,
      allTags: allTags.tags as Array<Tag>,
      allScheduleStreams: streamsResponse.entries.map((e) => e.schedule_stream),
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, url, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again, as the list does.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.schedule.scheduleExportUpdate({
        ref_id: id,
        name:
          row.row === "name"
            ? { should_change: true, value: row.name }
            : { should_change: false },
        schedule_stream_ref_ids:
          row.row === "streams"
            ? {
                should_change: true,
                value: fixSelectOutputEntityId(row.scheduleStreamRefIds) ?? [],
              }
            : { should_change: false },
      });
      return noErrorNoData();
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "archive": {
        await apiClient.schedule.scheduleExportArchive({
          ref_id: id,
        });

        return redirect(
          `/app/workspace/calendar/schedule/export?${url.searchParams}`,
        );
      }

      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.SCHEDULE_EXPORT, id),
          content: [],
        });

        return redirect(
          `/app/workspace/calendar/schedule/export/${id}?${url.searchParams}`,
        );
      }

      case "remove": {
        await apiClient.schedule.scheduleExportRemove({
          ref_id: id,
        });

        return redirect(
          `/app/workspace/calendar/schedule/export?${url.searchParams}`,
        );
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction = basicShouldRevalidate;

export default function ScheduleExportViewOne() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const [query] = useSearchParams();
  const isBigScreen = useBigScreen();
  const [hasCopiedExternalUrl, setHasCopiedExternalUrl] = useState(false);
  const serviceProperties = useServiceProperties();

  const inputsEnabled =
    navigation.state === "idle" && !loaderData.scheduleExport.archived;
  const rowAction = `/app/workspace/calendar/schedule/export/${loaderData.scheduleExport.ref_id}`;
  const streams = useInlineRow({
    action: rowAction,
    row: "streams",
    saved: loaderData.scheduleExport.schedule_stream_ref_ids as Array<string>,
    toFields: (value: Array<string>) => ({
      scheduleStreamRefIds: value.join(","),
    }),
  });
  const externalCalendarUrl = `${serviceProperties.webUiUrl}${PUBLIC_SCHEDULE_EXPORT_PATH}/${loaderData.scheduleExport.external_id}`;

  async function copyExternalCalendarUrl() {
    await navigator.clipboard.writeText(externalCalendarUrl);
    setHasCopiedExternalUrl(true);
  }

  return (
    <EntityPanel
      kind="leaf"
      key={`schedule-export-${loaderData.scheduleExport.ref_id}`}
      entityType={NamedEntityTag.SCHEDULE_EXPORT}
      entityRefId={loaderData.scheduleExport.ref_id}
      fakeKey={`schedule-export-${loaderData.scheduleExport.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.scheduleExport.archived}
      returnLocation={`/app/workspace/calendar/schedule/export?${query}`}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard id="schedule-export-properties" title="Properties">
        <Stack
          direction={isBigScreen ? "row" : "column"}
          spacing={1.25}
          useFlexGap
        >
          <Box sx={{ flexGrow: 1 }}>
            <InlineTextRow
              action={rowAction}
              row="name"
              field="name"
              label="Name"
              saved={loaderData.scheduleExport.name}
              inputsEnabled={inputsEnabled}
              validate={needsText("An export needs a name")}
            />
          </Box>

          <FormControl fullWidth={!isBigScreen} sx={{ minWidth: 0 }}>
            <TagsEditor
              name="tags_names"
              allTags={loaderData.allTags}
              defaultValue={loaderData.tags.map((t) => t.ref_id)}
              inputsEnabled={inputsEnabled}
              owner={entityLinkStd(
                NamedEntityTag.SCHEDULE_EXPORT,
                loaderData.scheduleExport.ref_id,
              )}
            />
          </FormControl>
        </Stack>

        <InlineRowField id="streams" label="Calendar Streams" row={streams}>
          <FormControl fullWidth>
            <ScheduleStreamMultiSelect
              labelId="inline-row-streams-label"
              name="scheduleStreamRefIds"
              readOnly={!inputsEnabled}
              allScheduleStreams={loaderData.allScheduleStreams}
              defaultValue={streams.value}
              onChange={(refIds) => streams.commit(refIds)}
            />
          </FormControl>
        </InlineRowField>

        <FormControl fullWidth>
          <InputLabel
            htmlFor="externalCalendarUrl-input"
            id="externalCalendarUrl"
          >
            External Calendar URL
          </InputLabel>
          <OutlinedInput
            id="externalCalendarUrl-input"
            label="External Calendar URL"
            name="externalCalendarUrl"
            readOnly
            value={externalCalendarUrl}
            endAdornment={
              <InputAdornment position="end">
                <Button
                  variant="outlined"
                  onClick={copyExternalCalendarUrl}
                  disabled={hasCopiedExternalUrl}
                >
                  {hasCopiedExternalUrl ? "Copied" : "Copy"}
                </Button>
              </InputAdornment>
            }
          />
        </FormControl>
      </SectionCard>

      <SectionCard
        title="Note"
        actions={
          <SectionActions
            id="schedule-export-note"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Create Note",
                value: "create-note",
                highlight: false,
                disabled: loaderData.note !== null,
              }),
            ]}
          />
        }
      >
        {loaderData.note && (
          <EntityNoteEditor
            initialNote={loaderData.note}
            inputsEnabled={inputsEnabled}
          />
        )}
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (_params, searchParams) =>
    `/app/workspace/calendar/schedule/export?${searchParams}`,
  ParamsSchema,
  {
    notFound: (params) => `Could not find export #${params.id}!`,
    error: (params) =>
      `There was an error loading export #${params.id}! Please try again!`,
  },
);
