import type { TimePlanQuestion } from "@jupiter/webapi-client";
import { FormControl, FormLabel } from "@mui/material";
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
} from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { periodName } from "#/core/common/recurring-task-period";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { noErrorNoData } from "#/core/infra/action-result";
import {
  InlineTextRow,
  needsText,
} from "#/core/infra/component/inline-text-row";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StrataSection } from "#/core/infra/component/strata-section";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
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

// Its one row, the name (ADR 0029). The period is fixed at create.
const RowFormSchema = z.object({ row: z.literal("name"), name: z.string() });

const UpdateFormSchema = z.discriminatedUnion("intent", [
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
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again, as its title shows the name.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.timePlans.timePlanQuestionUpdate({
        ref_id: id,
        name: { should_change: true, value: row.name },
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
        await apiClient.timePlans.timePlanQuestionArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/time-plans/questions`);
      }

      case "remove": {
        await apiClient.timePlans.timePlanQuestionRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/time-plans/questions`);
      }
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
  const timePlanQuestion = loaderData.timePlanQuestion;
  const inputsEnabled =
    navigation.state === "idle" && !timePlanQuestion.archived;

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
      >
        <InlineTextRow
          action={`/app/workspace/apps/time-plans/questions/${timePlanQuestion.ref_id}`}
          row="name"
          field="name"
          label="Name"
          saved={timePlanQuestion.name}
          inputsEnabled={inputsEnabled}
          validate={needsText("A question needs a name")}
        />

        <FormControl fullWidth>
          <FormLabel id="period">Period</FormLabel>
          {periodName(timePlanQuestion.period)}
        </FormControl>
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
