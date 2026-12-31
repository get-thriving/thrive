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

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    fromAddress: z.string(),
    fromName: z.string(),
    toAddress: z.string(),
    subject: z.string(),
    body: z.string(),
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

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Email task"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const response = await apiClient.pushIntegrations.emailTaskLoad({
      ref_id: id,
      allow_archived: true,
    });

    return {
      emailTask: response.email_task,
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
        await apiClient.pushIntegrations.emailTaskUpdate({
          ref_id: id,
          from_address: {
            should_change: true,
            value: form.fromAddress,
          },
          from_name: {
            should_change: true,
            value: form.fromName,
          },
          to_address: {
            should_change: true,
            value: form.toAddress,
          },
          subject: {
            should_change: true,
            value: form.subject,
          },
          body: {
            should_change: true,
            value: form.body,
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

        return redirect(`/app/workspace/push-integrations/email-tasks`);
      }

      case "archive": {
        await apiClient.pushIntegrations.emailTaskArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/push-integrations/email-tasks`);
      }

      case "remove": {
        await apiClient.pushIntegrations.emailTaskRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/push-integrations/email-tasks`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function EmailTask() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled =
    navigation.state === "idle" && !loaderData.emailTask.archived;

  return (
    <EntityPanel
      kind="leaf"
      key={`email-task-${loaderData.emailTask.ref_id}`}
      entityType={NamedEntityTag.EMAIL_TASK}
      entityRefId={loaderData.emailTask.ref_id}
      fakeKey={`email-tasks-${loaderData.emailTask.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.emailTask.archived}
      returnLocation="/app/workspace/push-integrations/email-tasks"
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="Properties"
        actions={
          <SectionActions
            id="email-task-properties"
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
          <InputLabel htmlFor="fromAddress-input" id="fromAddress">
            From Address
          </InputLabel>
          <OutlinedInput
            id="fromAddress-input"
            label="From Address"
            name="fromAddress"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.emailTask.from_address}
          />
          <FieldError actionResult={actionData} fieldName="/from_address" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel htmlFor="fromName-input" id="fromName">
            From Name
          </InputLabel>
          <OutlinedInput
            id="fromName-input"
            label="From Name"
            name="fromName"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.emailTask.from_name}
          />
          <FieldError actionResult={actionData} fieldName="/from_name" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel htmlFor="toAddress-input" id="toAddress">
            To Address
          </InputLabel>
          <OutlinedInput
            id="toAddress-input"
            label="To Address"
            name="toAddress"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.emailTask.to_address}
          />
          <FieldError actionResult={actionData} fieldName="/to_address" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel htmlFor="subject-input" id="subject">
            Subject
          </InputLabel>
          <OutlinedInput
            id="subject-input"
            label="Subject"
            name="subject"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.emailTask.subject}
          />
          <FieldError actionResult={actionData} fieldName="/subject" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel htmlFor="body-input" id="body">
            Body
          </InputLabel>
          <OutlinedInput
            id="body-input"
            multiline
            minRows={2}
            maxRows={4}
            label="Body"
            name="body"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.emailTask.body}
          />
          <FieldError actionResult={actionData} fieldName="/body" />
        </FormControl>

        <PushGenerationFields
          extraInfo={loaderData.emailTask.generation_extra_info}
          schedulingParams={loaderData.emailTask.scheduling_params}
          inputsEnabled={inputsEnabled}
          actionData={actionData}
        />
      </SectionCard>

      <GeneratedInboxTask inboxTask={loaderData.inboxTask} />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/push-integrations/email-tasks",
  ParamsSchema,
  {
    notFound: (params) => `Could not find email task #${params.id}!`,
    error: (params) =>
      `There was an error loading email task #${params.id}! Please try again!`,
  },
);
