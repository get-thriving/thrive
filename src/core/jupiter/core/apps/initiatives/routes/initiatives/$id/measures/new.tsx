import type {
  BigPlanSummary,
  ChoreSummary,
  HabitSummary,
  InitiativeMeasureEntry,
  MetricSummary,
  SmartListSummary,
  Workspace,
} from "@jupiter/webapi-client";
import { InitiativeMeasureRole, NamedEntityTag } from "@jupiter/webapi-client";
import { Stack, Typography } from "@mui/material";
import { useContext, useState } from "react";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm, parseParams, parseQuery } from "zodix";

import { initiativeRange } from "#/core/apps/initiatives/initiative-range";
import { InitiativeMeasureRoleSelect } from "#/core/apps/initiatives/sub/measure/component/role-select";
import { InitiativeSubjectIcon } from "#/core/apps/initiatives/sub/measure/component/subject-icon";
import type { SubjectToPick } from "#/core/apps/initiatives/sub/measure/component/subject-picker";
import { InitiativeSubjectPicker } from "#/core/apps/initiatives/sub/measure/component/subject-picker";
import { InitiativeTargetEditor } from "#/core/apps/initiatives/sub/measure/component/target-editor";
import { newMeasureLocation } from "#/core/apps/initiatives/sub/measure/for-initiative";
import { loadSubjectFacts } from "#/core/apps/initiatives/sub/measure/load-subject-facts.server";
import { initiativeMeasureRoleName } from "#/core/apps/initiatives/sub/measure/role";
import {
  INITIATIVE_SUBJECT_TAGS,
  initiativeSubjectKind,
  parseInitiativeSubject,
} from "#/core/apps/initiatives/sub/measure/subject";
import type { InitiativeSubjectFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import { InitiativeTargetField } from "#/core/apps/initiatives/sub/measure/target";
import type { InitiativeRange } from "#/core/apps/initiatives/sub/measure/target-draft";
import {
  draftToTarget,
  newTargetDraft,
  targetDraftProblem,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import { entityLinkStd } from "#/core/common/entity-link";
import { periodName } from "#/core/common/recurring-task-period";
import type { ActionResult } from "#/core/infra/action-result";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import {
  ActionsPosition,
  SectionCard,
} from "#/core/infra/component/section-card";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

const ParamsSchema = z.object({
  id: z.string(),
});

const QuerySchema = z.object({
  role: z.nativeEnum(InitiativeMeasureRole).optional().catch(undefined),
  subject: z.string().optional(),
});

const CreateFormSchema = z.object({
  role: z.nativeEnum(InitiativeMeasureRole),
  subject: z.string(),
  target: InitiativeTargetField,
});

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: "Add to initiative",
};

/**
 * Without a subject in the query, what there is to pick one from. With one, what there
 * is to know about it, to set its target.
 */
export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const query = parseQuery(request, QuerySchema);
  const subject = query.subject ? parseInitiativeSubject(query.subject) : null;

  try {
    const { initiative, measures } = await apiClient.initiatives.initiativeLoad(
      {
        ref_id: id,
        allow_archived: false,
      },
    );
    const common = {
      initiative,
      measures: measures as Array<InitiativeMeasureEntry>,
      role: query.role ?? null,
    };
    if (subject !== null) {
      return {
        ...common,
        facts: await loadSubjectFacts(
          apiClient,
          subject,
          initiativeRange(initiative).start,
        ),
        tags: [],
        subjects: [],
      };
    }

    const summaries = await apiClient.application.getSummaries({
      include_workspace: true,
      include_metrics: true,
      include_smart_lists: true,
      include_big_plans: true,
      include_habits: true,
      include_chores: true,
    });
    const workspace = summaries.workspace as Workspace;
    return {
      ...common,
      facts: null,
      tags: INITIATIVE_SUBJECT_TAGS.filter((tag) =>
        isWorkspaceFeatureAvailable(
          workspace,
          initiativeSubjectKind(tag).feature,
        ),
      ),
      subjects: [
        ...pickable(
          NamedEntityTag.METRIC,
          summaries.metrics as Array<MetricSummary> | null,
        ),
        ...pickable(
          NamedEntityTag.SMART_LIST,
          summaries.smart_lists as Array<SmartListSummary> | null,
        ),
        ...pickable(
          NamedEntityTag.BIG_PLAN,
          summaries.big_plans as Array<BigPlanSummary> | null,
        ),
        ...pickable(
          NamedEntityTag.HABIT,
          summaries.habits as Array<HabitSummary> | null,
          (habit) => periodName(habit.period).toLowerCase(),
        ),
        ...pickable(
          NamedEntityTag.CHORE,
          summaries.chores as Array<ChoreSummary> | null,
        ),
      ],
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

function pickable<S extends { ref_id: string; name: string }>(
  tag: SubjectToPick["tag"],
  summaries: S[] | null | undefined,
  detail?: (summary: S) => string,
): SubjectToPick[] {
  return (summaries ?? []).map((summary) => ({
    tag,
    refId: summary.ref_id,
    name: summary.name,
    detail: detail?.(summary),
  }));
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, CreateFormSchema);

  try {
    await apiClient.initiatives.initiativeMeasureCreate({
      initiative_ref_id: id,
      role: form.role,
      subject: form.subject,
      target: form.target,
    });
    return redirect(`/app/workspace/apps/initiatives/${id}`);
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function NewInitiativeMeasure() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";
  const { initiative, facts, role } = loaderData;

  return (
    <EntityPanel
      kind="leaflet"
      key="initiative-measures/new"
      fakeKey="initiative-measures/new"
      returnLocation={`/app/workspace/apps/initiatives/${initiative.ref_id}`}
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      {facts === null ? (
        <InitiativeSubjectPicker
          initiativeRefId={initiative.ref_id}
          role={role}
          tags={loaderData.tags}
          subjects={loaderData.subjects}
          measures={loaderData.measures.map((entry) => entry.measure)}
        />
      ) : (
        <NewTargetForm
          // Another subject starts from a target of its own.
          key={`${facts.tag}-${facts.refId}`}
          facts={facts}
          range={initiativeRange(initiative)}
          role={role ?? initiativeSubjectKind(facts.tag).bias}
          pickAnother={newMeasureLocation(initiative.ref_id, role)}
          inputsEnabled={inputsEnabled}
          actionResult={actionData}
        />
      )}
    </EntityPanel>
  );
}

interface NewTargetFormProps {
  facts: InitiativeSubjectFacts;
  range: InitiativeRange;
  role: InitiativeMeasureRole;
  pickAnother: string;
  inputsEnabled: boolean;
  actionResult: ActionResult<unknown> | undefined;
}

function NewTargetForm(props: NewTargetFormProps) {
  const { facts, range, inputsEnabled, actionResult } = props;
  const topLevelInfo = useContext(TopLevelInfoContext);
  const [role, setRole] = useState(props.role);
  const [draft, setDraft] = useState(() => newTargetDraft(facts, range));
  const problem = targetDraftProblem(draft, range);

  return (
    <SectionCard
      id="initiative-measure-create"
      title={initiativeSubjectKind(facts.tag).name}
      actionsPosition={ActionsPosition.BELOW}
      actions={
        <SectionActions
          id="initiative-measure-create"
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled}
          actions={[
            ActionSingle({
              text: `Add ${initiativeMeasureRoleName(role).toLowerCase()}`,
              value: "create",
              highlight: true,
              disabled: problem !== null,
            }),
            NavSingle({ text: "Pick another", link: props.pickAnother }),
          ]}
        />
      }
    >
      <input type="hidden" name="role" value={role} />
      <input
        type="hidden"
        name="subject"
        value={entityLinkStd(facts.tag, facts.refId)}
      />
      {problem === null && (
        <input
          type="hidden"
          name="target"
          value={JSON.stringify(draftToTarget(draft, range))}
        />
      )}

      <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
        <InitiativeSubjectIcon tag={facts.tag} color="action" />
        <Typography sx={{ fontWeight: 600 }}>{facts.name}</Typography>
      </Stack>
      <InitiativeMeasureRoleSelect
        value={role}
        inputsEnabled={inputsEnabled}
        onChange={setRole}
      />
      <InitiativeTargetEditor
        facts={facts}
        range={range}
        today={topLevelInfo.today}
        value={draft}
        inputsEnabled={inputsEnabled}
        onChange={setDraft}
      />
      {problem !== null && (
        <Typography variant="caption" color="text.secondary" role="status">
          {problem}
        </Typography>
      )}
      <FieldError actionResult={actionResult} fieldName="/subject" />
      <FieldError actionResult={actionResult} fieldName="/target" />
    </SectionCard>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("../..", ParamsSchema, {
  notFound: () => `Could not find what to add to the initiative!`,
  error: () => `There was an error adding to the initiative! Please try again!`,
});
