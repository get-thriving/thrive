import {
  NamedEntityTag,
  Difficulty,
  Eisen,
  InboxTaskStatus,
} from "@jupiter/webapi-client";
import { FormControl, InputLabel, OutlinedInput } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import {
  ActionSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import {
  SchedulingParamsFormFields,
  schedulingParamsUpdateArgs,
} from "@jupiter/core/common/scheduling-params-form";
import { GeneratedInboxTask } from "@jupiter/core/push_integrations/component/generated-inbox-task";
import { PushGenerationFields } from "@jupiter/core/push_integrations/component/generation-fields";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Slack task"),
};
const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    user: z.string(),
    channel: z.string(),
    message: z.string(),
    generationName: z.string().optional(),
    generationStatus: z.nativeEnum(InboxTaskStatus).optional(),
    generationEisen: z.nativeEnum(Eisen),
    generationDifficulty: z.nativeEnum(Difficulty),
    generationActionableDate: z.string().optional(),
    generationDueDate: z.string().optional(),
    ...SchedulingParamsFormFields,
  }),
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
]);

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const response = await apiClient.pushIntegrations.slackTaskLoad({
      ref_id: id,
      allow_archived: true,
    });

    return {
      slackTask: response.slack_task,
      inboxTask: response.inbox_task,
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
        await apiClient.pushIntegrations.slackTaskUpdate({
          ref_id: id,
          user: {
            should_change: true,
            value: form.user,
          },
          channel: {
            should_change: true,
            value: form.channel,
          },
          message: {
            should_change: true,
            value: form.message,
          },
          generation_name: {
            should_change: true,
            value: form.generationName ? form.generationName : undefined,
          },
          generation_status: {
            should_change: true,
            value: form.generationStatus,
          },
          generation_eisen: {
            should_change: true,
            value: form.generationEisen,
          },
          generation_difficulty: {
            should_change: true,
            value: form.generationDifficulty,
          },
          generation_actionable_date: {
            should_change: true,
            value:
              form.generationActionableDate !== undefined &&
              form.generationActionableDate !== ""
                ? form.generationActionableDate
                : undefined,
          },
          generation_due_date: {
            should_change: true,
            value:
              form.generationDueDate !== undefined &&
              form.generationDueDate !== ""
                ? form.generationDueDate
                : undefined,
          },
          ...schedulingParamsUpdateArgs(form),
        });

        return redirect(`/app/workspace/push-integrations/slack-tasks`);
      }

      case "archive": {
        await apiClient.pushIntegrations.slackTaskArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/push-integrations/slack-tasks`);
      }

      case "remove": {
        await apiClient.pushIntegrations.slackTaskRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/push-integrations/slack-tasks`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function SlackTask() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled =
    navigation.state === "idle" && !loaderData.slackTask.archived;

  return (
    <EntityPanel
      kind="leaf"
      key={`slack-task-${loaderData.slackTask.ref_id}`}
      entityType={NamedEntityTag.SLACK_TASK}
      entityRefId={loaderData.slackTask.ref_id}
      fakeKey={`slack-tasks/${loaderData.slackTask.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.slackTask.archived}
      returnLocation="/app/workspace/push-integrations/slack-tasks"
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="Properties"
        actions={
          <SectionActions
            id="slack-task-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Save",
                value: "update",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <FormControl fullWidth>
          <InputLabel htmlFor="user-input" id="user">
            User
          </InputLabel>
          <OutlinedInput
            id="user-input"
            label="User"
            name="user"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.slackTask.user}
          />
          <FieldError actionResult={actionData} fieldName="/user" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel htmlFor="channel-input" id="channel">
            Channel
          </InputLabel>
          <OutlinedInput
            id="channel-input"
            label="Channel"
            name="channel"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.slackTask.channel}
          />
          <FieldError actionResult={actionData} fieldName="/channel" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel htmlFor="message-input" id="message">
            Message
          </InputLabel>
          <OutlinedInput
            id="message-input"
            label="Message"
            name="message"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.slackTask.message}
          />
          <FieldError actionResult={actionData} fieldName="/message" />
        </FormControl>

        <PushGenerationFields
          extraInfo={loaderData.slackTask.generation_extra_info}
          schedulingParams={loaderData.slackTask.scheduling_params}
          inputsEnabled={inputsEnabled}
          actionData={actionData}
        />
      </SectionCard>

      <GeneratedInboxTask inboxTask={loaderData.inboxTask} />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/push-integrations/slack-tasks",
  ParamsSchema,
  {
    notFound: (params) => `Could not find slack task #${params.id}!`,
    error: (params) =>
      `There was an error loading slack task #${params.id}! Please try again!`,
  },
);
