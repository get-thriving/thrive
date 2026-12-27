import type { AspectSummary } from "@jupiter/webapi-client";
import {
  FormControl,
  InputLabel,
  OutlinedInput,
  Stack,
  Typography,
  Button,
  Collapse,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm } from "zodix";
import { useContext, useEffect, useRef, useState } from "react";

import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { AspectSelect } from "#/core/apps/life_plan/sub/aspects/component/select";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  SectionCard,
  ActionsPosition,
} from "#/core/infra/component/section-card";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { handleActionApiError } from "#/core/infra/errors.server";
import {
  CREATE_AND_ANOTHER_INTENT,
  createAnotherLocation,
  isCreateAndAnother,
  onCreateNameKeyDown,
} from "#/core/infra/create-and-another";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const CreateFormSchema = z.object({
  intent: z.string().optional(),
  parentAspectRefId: z.string(),
  name: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: "New aspect",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const summaryResponse = await apiClient.application.getSummaries({
    include_aspects: true,
  });

  return {
    rootAspect: summaryResponse.root_aspect as AspectSummary,
    allAspects: summaryResponse.aspects as Array<AspectSummary>,
  };
}

export async function action({ request, url }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const response = await apiClient.lifePlan.aspectCreate({
      parent_aspect_ref_id: form.parentAspectRefId,
      name: form.name,
    });

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(
      `/app/workspace/apps/life-plan/aspects/${response.new_aspect.ref_id}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

/** The fields shown without opening "More fields". */
const FIELDS_IN_VIEW = ["/name"];

/**
 * The form for an aspect. It is short (ADR 0029), as a todo's is: ↵ in the name
 * makes it and starts the next, ⌘↵ makes it and opens it; the optional fields are under "More fields".
 */
export default function NewAspect() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();

  const inputsEnabled = navigation.state === "idle";
  // A field the WebAPI refused, other than those in view, is shown.
  const refusedHiddenField =
    actionData?.theType === "some-error-no-data" &&
    Object.keys(actionData.fieldErrors).some(
      (field) => !FIELDS_IN_VIEW.includes(field),
    );
  const [moreFields, setMoreFields] = useState(false);
  const showMoreFields = moreFields || refusedHiddenField;
  // The form is opened to make an aspect, and starts at its name.
  const nameRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    nameRef.current?.focus({ preventScroll: true });
  }, []);

  return (
    <EntityPanel
      kind="leaflet"
      key="aspects/new"
      fakeKey={"aspects/new"}
      returnLocation="/app/workspace/apps/life-plan/aspects"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="New Aspect"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="aspect-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "aspect-create",
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                id: "aspect-create-and-another",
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
            onKeyDown={onCreateNameKeyDown}
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            type="text"
            placeholder="Aspect name"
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
            aria-controls="aspect-create-more-fields"
            onClick={() => setMoreFields(!showMoreFields)}
          >
            {showMoreFields ? "Fewer fields" : "More fields"}
          </Button>
        </Stack>

        {/* Kept in the page when closed, so what they hold is posted. */}
        <Collapse in={showMoreFields} id="aspect-create-more-fields">
          <Stack spacing={2} useFlexGap>
            <FormControl fullWidth>
              <AspectSelect
                name="parentAspectRefId"
                label="Parent Aspect"
                inputsEnabled={inputsEnabled}
                disabled={false}
                allAspects={loaderData.allAspects}
                defaultValue={loaderData.rootAspect.ref_id}
              />
              <FieldError
                actionResult={actionData}
                fieldName="/parent_aspect_ref_id"
              />
            </FormControl>
          </Stack>
        </Collapse>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/life-plan/aspects",
  ParamsSchema,
  {
    notFound: () => `Could not find the aspect!`,
    error: () => `There was an error creating the aspect! Please try again!`,
  },
);
