import type { TimePlanQuestion } from "@jupiter/webapi-client";
import {
  FormControl,
  FormLabel,
  InputLabel,
  OutlinedInput,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useLoaderData,
  useNavigation,
  useParams,
} from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { periodName } from "#/core/common/recurring-task-period";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    name: z.string(),
  }),
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Question"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.timePlans.timePlanQuestionLoad({
      ref_id: id,
      allow_archived: true,
    });

    return {
      timePlanQuestion: result.time_plan_question as TimePlanQuestion,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "update": {
        await apiClient.timePlans.timePlanQuestionUpdate({
          ref_id: id,
          name: {
            should_change: true,
            value: form.name,
          },
        });

        return redirect(`/app/workspace/apps/time-plans/questions/${id}`);
      }

      case "archive": {
        await apiClient.timePlans.timePlanQuestionArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/time-plans/questions/${id}`);
      }

      case "remove": {
        await apiClient.timePlans.timePlanQuestionRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/time-plans/questions`);
      }

      default:
        throw new Response("Bad Intent", { status: 500 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function TimePlanQuestionDetail() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const { id } = useParams();
  const inputsEnabled = navigation.state === "idle";

  const timePlanQuestion = loaderData.timePlanQuestion;

  return (
    <EntityPanel
      kind="leaf"
      key={`time-plans/questions/${timePlanQuestion.ref_id}`}
      fakeKey={`time-plans/questions/${timePlanQuestion.ref_id}`}
      returnLocation="/app/workspace/apps/time-plans/questions"
      inputsEnabled={inputsEnabled}
      showArchiveAndRemoveButton
      entityArchived={timePlanQuestion.archived}
    >
      <GlobalError actionResult={actionData} />

      <StrataSection
        id="time-plan-question-section"
        fixed
        title={`Question #${timePlanQuestion.name}`}
        actions={
          <SectionActions
            id={`time-plan-question-${timePlanQuestion.ref_id}-actions`}
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "time-plan-question-update",
                text: "Update",
                value: "update",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <FormControl fullWidth>
          <InputLabel htmlFor="name-input" id="name">
            Name
          </InputLabel>
          <OutlinedInput
            id="name-input"
            label="Name"
            name="name"
            defaultValue={timePlanQuestion.name}
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
          />
          <FieldError actionResult={actionData} fieldName="/name/value" />
          <FieldError actionResult={actionData} fieldName="/name" />
        </FormControl>

        <FormControl fullWidth>
          <FormLabel id="period">Period</FormLabel>
          {periodName(timePlanQuestion.period)}
        </FormControl>

        <input name="id" type="hidden" value={id ?? timePlanQuestion.ref_id} />
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  `/app/workspace/apps/time-plans/questions`,
  ParamsSchema,
  {
    notFound: (params) => `Could not find time plan question #${params.id}!`,
    error: (params) =>
      `There was an error loading time plan question #${params.id}! Please try again!`,
  },
);
