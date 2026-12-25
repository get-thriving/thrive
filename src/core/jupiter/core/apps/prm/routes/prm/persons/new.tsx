import type { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { Difficulty, Eisen, Schedulability } from "@jupiter/webapi-client";
import { FormControl, InputLabel, OutlinedInput } from "@mui/material";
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
import { parseForm } from "zodix";
import { useContext, useState } from "react";

import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { RecurringTaskGenParamsBlock } from "#/core/common/component/recurring-task-gen-params-block";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import {
  SectionCard,
  ActionsPosition,
} from "#/core/infra/component/section-card";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { CircleMultiSelect } from "#/core/apps/prm/sub/circle/components/multi-select";
import { fixSelectOutputEntityId, selectZod } from "#/core/common/select-form";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import {
  CREATE_AND_ANOTHER_INTENT,
  createAnotherLocation,
  isCreateAndAnother,
} from "#/core/infra/create-and-another";
import {
  SchedulingParamsFormFields,
  schedulingParamsCreateArgs,
} from "#/core/common/scheduling-params-form";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const CreateFormSchema = z.object({
  intent: z.string().optional(),
  name: z.string(),
  circleRefIds: selectZod(z.string()),
  catchUpPeriod: z.string(),
  catchUpEisen: z.nativeEnum(Eisen).optional(),
  catchUpDifficulty: z.nativeEnum(Difficulty).optional(),
  catchUpActionableFromDay: z.string().optional(),
  catchUpActionableFromMonth: z.string().optional(),
  catchUpDueAtDay: z.string().optional(),
  catchUpDueAtMonth: z.string().optional(),
  ...SchedulingParamsFormFields,
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New person",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  try {
    const result = await apiClient.prm.circleFind({
      allow_archived: false,
    });
    const settings = await apiClient.prm.personLoadSettings({});

    return {
      allCircles: result.circles,
      maxCirclesPerPerson: settings.max_circles_per_person,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, url }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const result = await apiClient.prm.personCreate({
      name: form.name,
      circle_ref_ids: fixSelectOutputEntityId(form.circleRefIds) || [],
      catch_up_period:
        form.catchUpPeriod === "none"
          ? undefined
          : (form.catchUpPeriod as RecurringTaskPeriod),
      catch_up_eisen:
        form.catchUpPeriod === "none"
          ? undefined
          : (form.catchUpEisen as Eisen),
      catch_up_difficulty:
        form.catchUpPeriod === "none"
          ? undefined
          : (form.catchUpDifficulty as Difficulty),
      catch_up_actionable_from_day:
        form.catchUpPeriod === "none"
          ? undefined
          : form.catchUpActionableFromDay === undefined ||
              form.catchUpActionableFromDay === ""
            ? undefined
            : parseInt(form.catchUpActionableFromDay),
      catch_up_actionable_from_month:
        form.catchUpPeriod === "none"
          ? undefined
          : form.catchUpActionableFromMonth === undefined ||
              form.catchUpActionableFromMonth === ""
            ? undefined
            : parseInt(form.catchUpActionableFromMonth),
      catch_up_due_at_day:
        form.catchUpPeriod === "none"
          ? undefined
          : form.catchUpDueAtDay === undefined || form.catchUpDueAtDay === ""
            ? undefined
            : parseInt(form.catchUpDueAtDay),
      catch_up_due_at_month:
        form.catchUpPeriod === "none"
          ? undefined
          : form.catchUpDueAtMonth === undefined ||
              form.catchUpDueAtMonth === ""
            ? undefined
            : parseInt(form.catchUpDueAtMonth),
      // Without a catch up period nothing gets generated, so there's
      // nothing to schedule either.
      ...schedulingParamsCreateArgs(
        form.catchUpPeriod === "none"
          ? { schedulability: Schedulability.NOT_SCHEDULABLE }
          : form,
      ),
    });

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(
      `/app/workspace/apps/prm/persons/${result.new_person.ref_id}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function NewPerson() {
  const loaderData = useLoaderData<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const inputsEnabled = navigation.state === "idle";
  const [catchUpPeriod, setCatchUpPeriod] = useState<
    RecurringTaskPeriod | "none"
  >("none");
  const [catchUpDifficulty, setCatchUpDifficulty] = useState<Difficulty>(
    Difficulty.EASY,
  );

  return (
    <EntityPanel
      kind="leaf"
      key="persons/new"
      fakeKey={"persons/new"}
      returnLocation="/app/workspace/apps/prm/persons"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="New Person"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="person-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "person-create",
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                id: "person-create-and-another",
                text: "Create & Another",
                value: CREATE_AND_ANOTHER_INTENT,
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
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
          />
          <FieldError actionResult={actionData} fieldName="/name" />
        </FormControl>

        <FormControl fullWidth>
          <CircleMultiSelect
            name="circleRefIds"
            label="Circles"
            inputsEnabled={inputsEnabled}
            disabled={false}
            allCircles={loaderData.allCircles}
            defaultValue={[]}
            maxSelections={loaderData.maxCirclesPerPerson}
          />
          <FieldError actionResult={actionData} fieldName="/circle_ref_ids" />
        </FormControl>

        <StandardDivider title="Catch Up" size="small" />

        <RecurringTaskGenParamsBlock
          namePrefix="catchUp"
          fieldsPrefix="catch_up"
          allowNonePeriod
          period={"none"}
          onChangePeriod={setCatchUpPeriod}
          eisen={null}
          difficulty={null}
          onChangeDifficulty={setCatchUpDifficulty}
          actionableFromDay={null}
          actionableFromMonth={null}
          dueAtDay={null}
          dueAtMonth={null}
          inputsEnabled={inputsEnabled}
          actionData={actionData}
        />

        {catchUpPeriod !== "none" && (
          <SchedulingParamsBlock
            inputsEnabled={inputsEnabled}
            difficulty={catchUpDifficulty}
            actionData={actionData}
          />
        )}
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  `/app/workspace/apps/prm/persons`,
  ParamsSchema,
  {
    error: () => `There was an error creating the person! Please try again!`,
  },
);
