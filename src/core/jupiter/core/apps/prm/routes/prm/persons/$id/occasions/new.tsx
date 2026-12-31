import { OccasionKind } from "@jupiter/webapi-client";
import {
  Button,
  Collapse,
  FormControl,
  FormLabel,
  InputLabel,
  OutlinedInput,
  Stack,
  Typography,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useParams,
} from "react-router";
import { useContext, useEffect, useRef, useState } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { BirthdaySelect } from "#/core/common/component/birthday-select";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  SectionCard,
  ActionsPosition,
} from "#/core/infra/component/section-card";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { OccasionKindSelect } from "#/core/apps/prm/sub/person/sub/occasion/components/kind-select";
import { handleActionApiError } from "#/core/infra/errors.server";
import {
  CREATE_AND_ANOTHER_INTENT,
  createAnotherLocation,
  isCreateAndAnother,
  onCreateNameKeyDown,
} from "#/core/infra/create-and-another";
import {
  SchedulingParamsFormFields,
  schedulingParamsCreateArgs,
} from "#/core/common/scheduling-params-form";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { OCCASION_TASK_DIFFICULTY } from "#/core/common/sub/inbox_tasks/root";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({
  id: z.string(),
});

const CreateFormSchema = z.object({
  intent: z.string().optional(),
  name: z.string(),
  kind: z.nativeEnum(OccasionKind),
  date: z.string(),
  ...SchedulingParamsFormFields,
});

// The fields of the short form: the rest are under "More fields".
const FIELDS_IN_VIEW = ["/name"];

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: "New occasion",
};

export async function action({ request, url, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id: personId } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const result = await apiClient.prm.occasionCreate({
      person_ref_id: personId,
      name: form.name,
      kind: form.kind,
      date: form.date,
      ...schedulingParamsCreateArgs(form),
    });

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(
      `/app/workspace/apps/prm/persons/${personId}/occasions/${result.new_occasion.ref_id}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function OccasionNew() {
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const { id: personId } = useParams();

  const inputsEnabled = navigation.state === "idle";
  // A field the WebAPI refused, other than those in view, is shown.
  const refusedHiddenField =
    actionData?.theType === "some-error-no-data" &&
    Object.keys(actionData.fieldErrors).some(
      (field) => !FIELDS_IN_VIEW.includes(field),
    );
  const [moreFields, setMoreFields] = useState(false);
  const showMoreFields = moreFields || refusedHiddenField;
  // The form is opened to make an occasion, and starts at its name.
  const nameRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    nameRef.current?.focus({ preventScroll: true });
  }, []);

  return (
    <EntityPanel
      kind="leaflet"
      key="occasions/new"
      fakeKey="occasions/new"
      returnLocation={`/app/workspace/apps/prm/persons/${personId}`}
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        id="occasion-properties"
        title="Properties"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="occasion-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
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
            inputRef={nameRef}
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            onKeyDown={onCreateNameKeyDown}
          />
          <FieldError actionResult={actionData} fieldName="/name" />
        </FormControl>

        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ flexGrow: 1 }}
          >
            ↵ creates and starts the next · ⌘↵ creates and opens
          </Typography>
          <Button
            size="small"
            aria-expanded={showMoreFields}
            aria-controls="occasion-create-more-fields"
            onClick={() => setMoreFields(!showMoreFields)}
          >
            {showMoreFields ? "Fewer fields" : "More fields"}
          </Button>
        </Stack>

        {/* Kept in the page when closed, so what they hold is posted. */}
        <Collapse in={showMoreFields} id="occasion-create-more-fields">
          <Stack spacing={2} useFlexGap>
            <FormControl fullWidth>
              <FormLabel id="kind">Kind</FormLabel>
              <OccasionKindSelect
                name="kind"
                defaultValue={OccasionKind.BIRTHDAY}
                inputsEnabled={inputsEnabled}
              />
              <FieldError actionResult={actionData} fieldName="/kind" />
            </FormControl>

            <FormControl fullWidth>
              <FormLabel id="date">Date</FormLabel>
              <BirthdaySelect
                name="date"
                inputsEnabled={inputsEnabled}
                allowNoneBirthday={false}
              />
              <FieldError actionResult={actionData} fieldName="/birthday" />
            </FormControl>

            <SchedulingParamsBlock
              inputsEnabled={inputsEnabled}
              difficulty={OCCASION_TASK_DIFFICULTY}
              actionData={actionData}
            />
          </Stack>
        </Collapse>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("../..", ParamsSchema, {
  error: () => `There was an error creating the occasion! Please try again!`,
});
