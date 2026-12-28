import type { Timezone } from "@jupiter/webapi-client";
import { ScheduleStreamSource } from "@jupiter/webapi-client";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Box,
  FormControl,
  FormControlLabel,
  FormHelperText,
  InputLabel,
  Switch,
  styled,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useActionData, useNavigation, useSearchParams } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { CheckboxAsString, parseForm } from "zodix";
import { EntitySummaryLink } from "@jupiter/core/common/component/entity-summary-link";
import { AppComponentTag } from "@jupiter/core/infra/component/app-component-tag";
import {
  EntityCard,
  EntityLink,
} from "@jupiter/core/infra/component/entity-card";
import { makeBranchErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { ScheduleStreamMultiSelect } from "@jupiter/core/apps/schedule/component/multi-select";
import { AdditionalTimezonesSelect } from "@jupiter/core/common/component/additional-timezones-select";
import { MAX_ADDITIONAL_TIMEZONES } from "@jupiter/core/common/timezone";
import { StandardDivider } from "@jupiter/core/infra/component/standard-divider";
import { TimeDiffTag } from "@jupiter/core/common/component/time-diff-tag";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { StrataSection } from "@jupiter/core/infra/component/strata-section";
import { InlineRowField } from "@jupiter/core/infra/component/inline-row";
import { useInlineRow } from "@jupiter/core/infra/component/use-inline-row";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import {
  SectionActions,
  ActionSingle,
} from "@jupiter/core/infra/component/section-actions";
import { selectZod } from "@jupiter/core/common/select-form";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("sync"),
    scheduleStreamRefIds: selectZod(z.string()),
    syncEvenIfNotModified: CheckboxAsString,
  }),
  z.object({
    intent: z.literal("row"),
    row: z.literal("timezones"),
    additionalTimezones: selectZod(z.string()),
  }),
]);

export const handle = {
  displayType: DisplayType.BRANCH,
  label: "Settings",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const [summaryResponse, response, settingsResponse] = await Promise.all([
    apiClient.application.getSummaries({
      include_schedule_streams: true,
    }),
    apiClient.schedule.scheduleExternalSyncLoadRuns({}),
    apiClient.calendar.calendarLoadSettings({}),
  ]);

  return {
    scheduleStreams: summaryResponse.schedule_streams ?? [],
    entries: response.entries,
    additionalTimezones: settingsResponse.additional_timezones,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "sync": {
        await apiClient.schedule.scheduleExternalSyncDo({
          sync_even_if_not_modified: form.syncEvenIfNotModified,
          filter_schedule_stream_ref_id: form.scheduleStreamRefIds,
        });

        return noErrorNoData();
      }

      case "row": {
        await apiClient.calendar.calendarUpdateSettings({
          additional_timezones: {
            should_change: true,
            value: form.additionalTimezones ?? [],
          },
        });

        return noErrorNoData();
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function CalendarSettings() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled = navigation.state === "idle";

  const [query] = useSearchParams();

  const timezones = useInlineRow({
    action: "/app/workspace/calendar/settings",
    row: "timezones",
    saved: loaderData.additionalTimezones,
    toFields: (value: Array<Timezone>) => ({
      additionalTimezones: value.join(","),
    }),
  });

  const scheduleStreamsByRefId = new Map(
    loaderData.scheduleStreams.map((stream) => [stream.ref_id, stream]),
  );

  return (
    <EntityPanel
      kind="branch"
      sectionsPanelId="calendar-settings"
      key="calendar-settings"
      returnLocation={`/app/workspace/calendar?${query}`}
    >
      <GlobalError actionResult={actionData} />

      <StrataSection
        id="calendar-timezones-section"
        title="Timezones"
        items={1}
      >
        <FormControl fullWidth>
          <InlineRowField
            id="timezones"
            label="Other Timezones"
            row={timezones}
          >
            <AdditionalTimezonesSelect
              id="additionalTimezones"
              label="Other Timezones"
              value={timezones.value}
              onChange={(value) => timezones.commit(value)}
              maxTimezones={MAX_ADDITIONAL_TIMEZONES}
              inputsEnabled={inputsEnabled}
            />
          </InlineRowField>
          <FormHelperText>
            Up to {MAX_ADDITIONAL_TIMEZONES} timezones shown next to the hours
            in the daily and weekly calendar, besides your own one.
          </FormHelperText>
        </FormControl>
      </StrataSection>

      <StrataSection
        id="calendar-external-sync-section"
        title="External Calendar Sync"
        items={1}
        actions={
          <SectionActions
            id="calendar-external-sync"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Sync",
                value: "sync",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <FormControl fullWidth>
          <InputLabel id="scheduleStreamRefIds">Schedule Streams</InputLabel>
          <ScheduleStreamMultiSelect
            labelId="scheduleStreamRefIds"
            label="Schedule Streams"
            name="scheduleStreamRefIds"
            readOnly={!inputsEnabled}
            allScheduleStreams={loaderData.scheduleStreams.filter(
              (ss) => ss.source === ScheduleStreamSource.EXTERNAL_ICAL,
            )}
          />
          <FieldError
            actionResult={actionData}
            fieldName="/filter_schedule_stream_ref_id"
          />
        </FormControl>

        <FormControl fullWidth>
          <FormControlLabel
            control={
              <Switch
                name="syncEvenIfNotModified"
                readOnly={!inputsEnabled}
                disabled={!inputsEnabled}
                defaultChecked={false}
              />
            }
            label="Sync Even If Not Modified"
          />
          <FieldError
            actionResult={actionData}
            fieldName="/sync_even_if_not_modified"
          />
        </FormControl>
      </StrataSection>

      <StrataSection
        id="calendar-previous-runs-section"
        title="Previous Runs"
        summary={`${loaderData.entries.length}`}
        items={loaderData.entries.length}
        split={{ size: 2, grow: true }}
      >
        {loaderData.entries.map((entry) => {
          return (
            <Accordion key={entry.ref_id}>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <AccordionHeader>
                  Run from <AppComponentTag source={entry.source} />
                  on {entry.today} from {entry.start_of_window} to{" "}
                  {entry.end_of_window}{" "}
                  {entry.sync_even_if_not_modified ? "and sync forced " : " "}
                  with {entry.entity_records.length}
                  {entry.even_more_entity_records ? "+" : ""} entities synced
                  <TimeDiffTag
                    today={topLevelInfo.today}
                    labelPrefix="from"
                    collectionTime={entry.created_time}
                  />
                </AccordionHeader>
              </AccordionSummary>

              <AccordionDetails>
                <ExternalSyncTargetsSection>
                  Synced Streams
                  {entry.per_stream_results.map((stream) => (
                    <EntityCard
                      key={`calendar-streams-${entry.ref_id}-${stream.schedule_stream_ref_id}`}
                    >
                      <EntityLink
                        to={`/app/workspace/calendar/schedule/stream/${stream.schedule_stream_ref_id}`}
                      >
                        {scheduleStreamsByRefId.get(
                          stream.schedule_stream_ref_id,
                        )?.name || "Archived Stream"}
                      </EntityLink>

                      {stream.error_msg && (
                        <Box>
                          <ErrorDisplay>{stream.error_msg}</ErrorDisplay>
                        </Box>
                      )}
                    </EntityCard>
                  ))}
                </ExternalSyncTargetsSection>

                {entry.entity_records.length > 0 && (
                  <>
                    <StandardDivider title="Entities" size="large" />
                    {entry.entity_records.map((record) => (
                      <EntityCard
                        key={`entities-${entry.ref_id}-${record.ref_id}`}
                      >
                        <EntitySummaryLink
                          today={topLevelInfo.today}
                          summary={record}
                        />
                      </EntityCard>
                    ))}
                  </>
                )}
              </AccordionDetails>
            </Accordion>
          );
        })}
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  (_params, searchParams) => `/app/workspace/calendar?${searchParams}`,
  ParamsSchema,
  {
    error: () =>
      `There was an error loading the calendar settings! Please try again!`,
  },
);

const AccordionHeader = styled(Box)(({ theme }) => ({
  display: "flex",
  alignItems: "center",
  gap: theme.spacing(1),
  flexWrap: "wrap",
}));

const ErrorDisplay = styled("pre")(({ theme }) => ({
  color: theme.palette.error.main,
  whiteSpace: "pre-wrap",
  wordBreak: "break-word",
}));

const ExternalSyncTargetsSection = styled(Box)(({ theme }) => ({
  display: "flex",
  alignItems: "center",
  gap: theme.spacing(1),
  flexWrap: "wrap",
  paddingBottom: theme.spacing(1),
}));
