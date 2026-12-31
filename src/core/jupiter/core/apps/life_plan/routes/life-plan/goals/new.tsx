import { GoalSummary, AspectSummary } from "@jupiter/webapi-client";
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
import { useContext, useState, useEffect, useRef } from "react";
import { z } from "zod";
import { parseForm } from "zodix";

import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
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
import { AspectSelect } from "#/core/apps/life_plan/sub/aspects/component/select";
import { GoalSelect } from "#/core/apps/life_plan/sub/goals/components/select";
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
  name: z.string(),
  aspect: z.string(),
  parent_goal: z.string().optional().default(""),
});

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: "New goal",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const summaryResponse = await apiClient.application.getSummaries({
    include_aspects: true,
    include_goals: true,
  });
  return {
    allAspects: summaryResponse.aspects as Array<AspectSummary>,
    rootAspect: summaryResponse.root_aspect as AspectSummary,
    allGoals: summaryResponse.goals as Array<GoalSummary>,
  };
}

export async function action({ request, url }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const response = await apiClient.lifePlan.goalCreate({
      name: form.name,
      aspect_ref_id: form.aspect,
      parent_goal_ref_id: form.parent_goal === "" ? null : form.parent_goal,
    });

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(
      `/app/workspace/apps/life-plan/goals/${response.new_goal.ref_id}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

/** The fields shown without opening "More fields". */
const FIELDS_IN_VIEW = ["/name", "/aspect_ref_id"];

/**
 * The form for a goal. It is short (ADR 0029), as a todo's is: ↵ in the name
 * makes it and starts the next, ⌘↵ makes it and opens it; the optional fields are under "More fields".
 */
export default function NewGoal() {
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
  // The form is opened to make a goal, and starts at its name.
  const nameRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    nameRef.current?.focus({ preventScroll: true });
  }, []);
  const [selectedAspectRefId, setSelectedAspectRefId] = useState<string>(
    loaderData.rootAspect.ref_id,
  );

  return (
    <EntityPanel
      kind="leaflet"
      key="goals/new"
      fakeKey={"goals/new"}
      returnLocation="/app/workspace/apps/life-plan/goals"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="New Goal"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="goal-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "goal-create",
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                id: "goal-create-and-another",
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
            placeholder="Goal name"
          />
          <FieldError actionResult={actionData} fieldName="/name" />
        </FormControl>

        <FormControl fullWidth>
          <AspectSelect
            name="aspect"
            label="Aspect"
            inputsEnabled={inputsEnabled}
            disabled={false}
            allAspects={loaderData.allAspects}
            value={selectedAspectRefId}
            onChange={setSelectedAspectRefId}
          />
          <FieldError actionResult={actionData} fieldName="/aspect_ref_id" />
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
            aria-controls="goal-create-more-fields"
            onClick={() => setMoreFields(!showMoreFields)}
          >
            {showMoreFields ? "Fewer fields" : "More fields"}
          </Button>
        </Stack>

        {/* Kept in the page when closed, so what they hold is posted. */}
        <Collapse in={showMoreFields} id="goal-create-more-fields">
          <Stack spacing={2} useFlexGap>
            <FormControl fullWidth>
              <GoalSelect
                name="parent_goal"
                label="Parent Goal"
                inputsEnabled={inputsEnabled}
                disabled={false}
                onlyForAspect={selectedAspectRefId}
                allGoals={loaderData.allGoals}
                defaultValue={null}
              />
              <FieldError
                actionResult={actionData}
                fieldName="/parent_goal_ref_id"
              />
            </FormControl>
          </Stack>
        </Collapse>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/life-plan/goals",
  ParamsSchema,
  {
    notFound: () => `Could not create the goal!`,
    error: () => `There was an error creating the goal! Please try again!`,
  },
);
