import type { JournalQuestion } from "@jupiter/webapi-client";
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
    const result = await apiClient.journals.journalQuestionLoad({
      ref_id: id,
      allow_archived: true,
    });

    return {
      journalQuestion: result.journal_question as JournalQuestion,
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
      await apiClient.journals.journalQuestionUpdate({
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
        await apiClient.journals.journalQuestionArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/journals/questions`);
      }

      case "remove": {
        await apiClient.journals.journalQuestionRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/journals/questions`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function JournalQuestionDetail() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const journalQuestion = loaderData.journalQuestion;
  const inputsEnabled =
    navigation.state === "idle" && !journalQuestion.archived;

  return (
    <EntityPanel
      kind="leaf"
      key={`journals/questions/${journalQuestion.ref_id}`}
      fakeKey={`journals/questions/${journalQuestion.ref_id}`}
      returnLocation="/app/workspace/apps/journals/questions"
      inputsEnabled={inputsEnabled}
      showArchiveAndRemoveButton
      entityArchived={journalQuestion.archived}
    >
      <GlobalError actionResult={actionData} />

      <StrataSection
        id="journal-question-section"
        fixed
        title={`Question #${journalQuestion.name}`}
      >
        <InlineTextRow
          action={`/app/workspace/apps/journals/questions/${journalQuestion.ref_id}`}
          row="name"
          field="name"
          label="Name"
          saved={journalQuestion.name}
          inputsEnabled={inputsEnabled}
          validate={needsText("A question needs a name")}
        />

        <FormControl fullWidth>
          <FormLabel id="period">Period</FormLabel>
          {periodName(journalQuestion.period)}
        </FormControl>
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  `/app/workspace/apps/journals/questions`,
  ParamsSchema,
  {
    notFound: (params) => `Could not find journal question #${params.id}!`,
    error: (params) =>
      `There was an error loading journal question #${params.id}! Please try again!`,
  },
);
