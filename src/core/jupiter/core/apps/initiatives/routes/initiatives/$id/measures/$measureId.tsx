import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { InitiativeMeasureRole } from "@jupiter/webapi-client";
import { Launch } from "@mui/icons-material";
import { Button, Stack, Typography } from "@mui/material";
import { useContext } from "react";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { Link, redirect, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { initiativeRange } from "#/core/apps/initiatives/initiative-range";
import { InitiativeMeasureRoleSelect } from "#/core/apps/initiatives/sub/measure/component/role-select";
import { InitiativeTargetEditor } from "#/core/apps/initiatives/sub/measure/component/target-editor";
import {
  initiativeSubjectKind,
  parseInitiativeSubject,
} from "#/core/apps/initiatives/sub/measure/subject";
import type { InitiativeSubjectFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import { measureEntryFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import { InitiativeTargetField } from "#/core/apps/initiatives/sub/measure/target";
import type { InitiativeRange } from "#/core/apps/initiatives/sub/measure/target-draft";
import {
  draftToTarget,
  targetDraftProblem,
  targetToDraft,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import { noErrorSomeData } from "#/core/infra/action-result";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import type { StrataLabel } from "#/core/infra/strata/strata-label";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

const ParamsSchema = z.object({
  id: z.string(),
  measureId: z.string(),
});

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({
    row: z.literal("role"),
    role: z.nativeEnum(InitiativeMeasureRole),
  }),
  z.object({ row: z.literal("target"), target: InitiativeTargetField }),
]);

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({ intent: z.literal("archive") }),
  z.object({ intent: z.literal("remove") }),
]);

const NO_CHANGE = { should_change: false } as const;

// How long typing in a box must stop for before what is typed is saved.
const TYPING_SAVE_AFTER_MS = 600;

// Its own name is of no use: it is known by what it is of.
const measureLabel: StrataLabel = ({ loaderData }) => {
  const entry = (loaderData as { entry?: InitiativeMeasureEntry } | undefined)
    ?.entry;
  return (entry && measureEntryFacts(entry)?.name) ?? "Target";
};

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: measureLabel,
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id, measureId } = parseParams(params, ParamsSchema);

  try {
    const { initiative, measures } = await apiClient.initiatives.initiativeLoad(
      {
        ref_id: id,
        allow_archived: true,
      },
    );
    const entry = measures.find(({ measure }) => measure.ref_id === measureId);
    if (entry === undefined) {
      throw new Response(null, { status: 404 });
    }
    return { initiative, entry };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id, measureId } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page; the initiative's list of them reloads.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      const result = await apiClient.initiatives.initiativeMeasureUpdate({
        ref_id: measureId,
        role:
          row.row === "role"
            ? { should_change: true, value: row.role }
            : NO_CHANGE,
        target:
          row.row === "target"
            ? { should_change: true, value: row.target }
            : NO_CHANGE,
      });
      return noErrorSomeData({ updated_measure: result.updated_measure });
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "archive": {
        await apiClient.initiatives.initiativeMeasureArchive({
          ref_id: measureId,
        });
        return redirect(`/app/workspace/apps/initiatives/${id}`);
      }

      case "remove": {
        await apiClient.initiatives.initiativeMeasureRemove({
          ref_id: measureId,
        });
        return redirect(`/app/workspace/apps/initiatives/${id}`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function InitiativeMeasureView() {
  const { initiative, entry } = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();

  const { measure } = entry;
  const inputsEnabled = navigation.state === "idle" && !initiative.archived;
  const facts = measureEntryFacts(entry);
  const subject = parseInitiativeSubject(measure.subject)!;
  const kind = initiativeSubjectKind(subject.tag);
  const path = `/app/workspace/apps/initiatives/${initiative.ref_id}`;

  return (
    <EntityPanel
      kind="leaflet"
      key={`initiative-measure-${measure.ref_id}`}
      fakeKey={`initiative-measure-${measure.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={measure.archived}
      returnLocation={path}
    >
      <GlobalError actionResult={actionData} />
      <Stack spacing={1.5} useFlexGap>
        {facts === null ? (
          <Typography color="text.secondary">
            This is about a {kind.name.toLowerCase()} you can no longer see. You
            can still take it out of the initiative.
          </Typography>
        ) : (
          <>
            <MeasureRows
              action={`${path}/measures/${measure.ref_id}`}
              entry={entry}
              facts={facts}
              range={initiativeRange(initiative)}
              inputsEnabled={inputsEnabled}
            />
            <Button
              startIcon={<Launch />}
              variant="outlined"
              size="small"
              component={Link}
              to={`${kind.path}/${subject.refId}`}
              sx={{ alignSelf: "flex-start" }}
            >
              Open the {kind.name.toLowerCase()}
            </Button>
          </>
        )}
      </Stack>
    </EntityPanel>
  );
}

interface MeasureRowsProps {
  action: string;
  entry: InitiativeMeasureEntry;
  facts: InitiativeSubjectFacts;
  range: InitiativeRange;
  inputsEnabled: boolean;
}

function MeasureRows(props: MeasureRowsProps) {
  const { action, facts, range, inputsEnabled } = props;
  const { measure } = props.entry;
  const topLevelInfo = useContext(TopLevelInfoContext);
  const role = useInlineRow({
    action,
    row: "role",
    saved: measure.role,
    toFields: (value: InitiativeMeasureRole) => ({ role: value }),
  });
  const target = useInlineRow({
    action,
    row: "target",
    saved: targetToDraft(measure.target, range),
    toFields: (draft) => ({
      target: JSON.stringify(draftToTarget(draft, range)),
    }),
    validate: (draft) => targetDraftProblem(draft, range),
  });
  return (
    <>
      <InlineRowField id="role" label="Counts as" row={role}>
        <InitiativeMeasureRoleSelect
          value={role.value}
          inputsEnabled={inputsEnabled}
          onChange={(value) => role.commit(value)}
        />
      </InlineRowField>
      <InlineRowField id="target" label="Target" row={target}>
        <InitiativeTargetEditor
          facts={facts}
          range={range}
          today={topLevelInfo.today}
          value={target.value}
          inputsEnabled={inputsEnabled}
          onChange={(draft, isTyping) =>
            target.commit(draft, isTyping ? TYPING_SAVE_AFTER_MS : undefined)
          }
        />
      </InlineRowField>
    </>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("../../..", ParamsSchema, {
  notFound: (params) => `Could not find target #${params.measureId}!`,
  error: (params) =>
    `There was an error loading target #${params.measureId}! Please try again!`,
});
