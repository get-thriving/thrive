import {
  Difficulty,
  Eisen,
  MetricDirection,
  RecurringTaskPeriod,
  NamedEntityTag,
} from "@jupiter/webapi-client";
import type { SelectChangeEvent } from "@mui/material";
import {
  Button,
  Collapse,
  FormControl,
  FormLabel,
  InputLabel,
  MenuItem,
  OutlinedInput,
  Select,
  Stack,
  Typography,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext, useEffect, useRef, useState } from "react";
import { z } from "zod";
import { CheckboxAsString, parseForm } from "zodix";

import { madeForInitiativeLocation } from "#/core/apps/initiatives/sub/measure/for-initiative";
import { periodName } from "#/core/common/recurring-task-period";
import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { MetricDirectionSelect } from "#/core/apps/metrics/component/direction-select";
import { IconSelector } from "#/core/infra/component/icon-selector";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { IsKeySelect } from "#/core/common/component/is-key-select";
import {
  ActionsPosition,
  SectionCard,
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
  isKey: CheckboxAsString,
  icon: z.string().optional(),
  metricDirection: z.nativeEnum(MetricDirection),
  collectionPeriod: z.union([
    z.nativeEnum(RecurringTaskPeriod),
    z.literal("none"),
  ]),
  collectionEisen: z.nativeEnum(Eisen).optional(),
  collectionDifficulty: z.nativeEnum(Difficulty).optional(),
  collectionActionableFromDay: z.string().optional(),
  collectionActionableFromMonth: z.string().optional(),
  collectionDueAtDay: z.string().optional(),
  collectionDueAtMonth: z.string().optional(),
  ...SchedulingParamsFormFields,
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New metric",
};

export async function action({ request, url }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const result = await apiClient.metrics.metricCreate({
      name: form.name,
      is_key: form.isKey,
      icon: form.icon,
      metric_direction: form.metricDirection,
      collection_period:
        form.collectionPeriod === "none"
          ? undefined
          : (form.collectionPeriod as RecurringTaskPeriod),
      collection_eisen:
        form.collectionPeriod === "none"
          ? undefined
          : (form.collectionEisen as Eisen),
      collection_difficulty:
        form.collectionPeriod === "none"
          ? undefined
          : (form.collectionDifficulty as Difficulty),
      collection_actionable_from_day:
        form.collectionPeriod === "none"
          ? undefined
          : form.collectionActionableFromDay === undefined ||
              form.collectionActionableFromDay === ""
            ? undefined
            : parseInt(form.collectionActionableFromDay),
      collection_actionable_from_month:
        form.collectionPeriod === "none"
          ? undefined
          : form.collectionActionableFromMonth === undefined ||
              form.collectionActionableFromMonth === ""
            ? undefined
            : parseInt(form.collectionActionableFromMonth),
      collection_due_at_day:
        form.collectionPeriod === "none"
          ? undefined
          : form.collectionDueAtDay === undefined ||
              form.collectionDueAtDay === ""
            ? undefined
            : parseInt(form.collectionDueAtDay),
      collection_due_at_month:
        form.collectionPeriod === "none"
          ? undefined
          : form.collectionDueAtMonth === undefined ||
              form.collectionDueAtMonth === ""
            ? undefined
            : parseInt(form.collectionDueAtMonth),
      ...schedulingParamsCreateArgs(form),
    });

    const forInitiative = madeForInitiativeLocation(
      url,
      NamedEntityTag.METRIC,
      result.new_metric.ref_id,
    );
    if (forInitiative !== null) {
      return redirect(forInitiative);
    }

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(`/app/workspace/apps/metrics/${result.new_metric.ref_id}`);
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

/** The fields shown without opening "More fields". */
const FIELDS_IN_VIEW = ["/name", "/is_key"];

/**
 * The form for a new metric. It is short (ADR 0029), as a todo's is: the
 * name and key; the rest, how it is shown and collected, under "More fields".
 */
export default function NewMetric() {
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const inputsEnabled = navigation.state === "idle";
  // A field the WebAPI refused, other than those in view, is shown.
  const refusedHiddenField =
    actionData?.theType === "some-error-no-data" &&
    Object.keys(actionData.fieldErrors).some(
      (field) => !FIELDS_IN_VIEW.includes(field),
    );
  const [moreFields, setMoreFields] = useState(false);
  const showMoreFields = moreFields || refusedHiddenField;
  // The form is opened to make a metric, and starts at its name.
  const nameRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    nameRef.current?.focus({ preventScroll: true });
  }, []);

  const [showCollectionParams, setShowCollectionParams] = useState(false);
  const [collectionDifficulty, setCollectionDifficulty] = useState<Difficulty>(
    Difficulty.EASY,
  );

  function handleChangeCollectionPeriod(event: SelectChangeEvent) {
    setShowCollectionParams(event.target.value !== "none");
  }

  return (
    <EntityPanel
      kind="leaf"
      key="metrics/new"
      fakeKey={"metrics/new"}
      returnLocation="/app/workspace/apps/metrics"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="New Metric"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="metric-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "metric-create",
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                id: "metric-create-and-another",
                text: "Create & Another",
                value: CREATE_AND_ANOTHER_INTENT,
              }),
            ]}
          />
        }
      >
        <Stack direction="row" spacing={1.25}>
          <FormControl fullWidth sx={{ flexGrow: 3 }}>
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

          <FormControl sx={{ flexGrow: 1 }}>
            <IsKeySelect
              name="isKey"
              defaultValue={false}
              inputsEnabled={inputsEnabled}
            />
            <FieldError actionResult={actionData} fieldName="/is_key" />
          </FormControl>
        </Stack>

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
            aria-controls="metric-create-more-fields"
            onClick={() => setMoreFields(!showMoreFields)}
          >
            {showMoreFields ? "Fewer fields" : "More fields"}
          </Button>
        </Stack>

        {/* Kept in the page when closed, so what they hold is posted. */}
        <Collapse in={showMoreFields} id="metric-create-more-fields">
          <Stack spacing={2} useFlexGap>
            <FormControl fullWidth>
              <InputLabel htmlFor="icon-input" id="icon">
                Icon
              </InputLabel>
              <IconSelector readOnly={!inputsEnabled} />
              <FieldError actionResult={actionData} fieldName="/icon" />
            </FormControl>

            <FormControl fullWidth>
              <FormLabel id="metricDirection">Direction</FormLabel>
              <MetricDirectionSelect
                name="metricDirection"
                defaultValue={MetricDirection.NONE}
                inputsEnabled={inputsEnabled}
              />
              <FieldError
                actionResult={actionData}
                fieldName="/metric_direction"
              />
            </FormControl>

            <StandardDivider title="Collection" size="large" />

            <FormControl fullWidth>
              <InputLabel id="collectionPeriod">Collection Period</InputLabel>
              <Select
                labelId="collectionPeriod"
                name="collectionPeriod"
                readOnly={!inputsEnabled}
                disabled={!inputsEnabled}
                onChange={handleChangeCollectionPeriod}
                defaultValue={"none"}
                label="Collection Period"
              >
                <MenuItem value={"none"}>None</MenuItem>
                {Object.values(RecurringTaskPeriod).map((period) => (
                  <MenuItem key={period} value={period}>
                    {periodName(period)}
                  </MenuItem>
                ))}
              </Select>
              <FieldError
                actionResult={actionData}
                fieldName="/collection_period"
              />
            </FormControl>

            {showCollectionParams && (
              <>
                <FormControl fullWidth>
                  <FormLabel id="collectionEisen">Eisenhower</FormLabel>
                  <EisenhowerSelect
                    name="collectionEisen"
                    defaultValue={Eisen.REGULAR}
                    inputsEnabled={inputsEnabled}
                  />
                  <FieldError
                    actionResult={actionData}
                    fieldName="/collection_eisen"
                  />
                </FormControl>

                <FormControl fullWidth>
                  <FormLabel id="collectionDifficulty">Difficulty</FormLabel>
                  <DifficultySelect
                    name="collectionDifficulty"
                    defaultValue={Difficulty.EASY}
                    inputsEnabled={inputsEnabled}
                    onChange={setCollectionDifficulty}
                  />
                  <FieldError
                    actionResult={actionData}
                    fieldName="/collection_difficulty"
                  />
                </FormControl>

                <FormControl fullWidth>
                  <InputLabel
                    htmlFor="collectionActionableFromDay-input"
                    id="collectionActionableFromDay"
                  >
                    Actionable From Day [Optional]
                  </InputLabel>
                  <OutlinedInput
                    id="collectionActionableFromDay-input"
                    type="number"
                    label="Actionable From Day"
                    name="collectionActionableFromDay"
                    readOnly={!inputsEnabled}
                    disabled={!inputsEnabled}
                    defaultValue={""}
                  />
                  <FieldError
                    actionResult={actionData}
                    fieldName="/collection_actionable_from_day"
                  />
                </FormControl>

                <FormControl fullWidth>
                  <InputLabel
                    htmlFor="collectionActionableFromMonth-input"
                    id="collectionActionableFromMonth"
                  >
                    Actionable From Month [Optional]
                  </InputLabel>
                  <OutlinedInput
                    id="collectionActionableFromMonth-input"
                    type="number"
                    label="Actionable From Month"
                    name="collectionActionableFromMonth"
                    readOnly={!inputsEnabled}
                    disabled={!inputsEnabled}
                    defaultValue={""}
                  />
                  <FieldError
                    actionResult={actionData}
                    fieldName="/collection_actionable_from_month"
                  />
                </FormControl>

                <FormControl fullWidth>
                  <InputLabel
                    htmlFor="collectionDueAtDay-input"
                    id="collectionDueAtDay"
                  >
                    Due At Day [Optional]
                  </InputLabel>
                  <OutlinedInput
                    id="collectionDueAtDay-input"
                    type="number"
                    label="Due At Day"
                    name="collectionDueAtDay"
                    readOnly={!inputsEnabled}
                    disabled={!inputsEnabled}
                    defaultValue={""}
                  />
                  <FieldError
                    actionResult={actionData}
                    fieldName="/collection_due_at_day"
                  />
                </FormControl>

                <FormControl fullWidth>
                  <InputLabel
                    htmlFor="collectionDueAtMonth-input"
                    id="collectionDueAtMonth"
                  >
                    Due At Month [Optional]
                  </InputLabel>
                  <OutlinedInput
                    id="collectionDueAtMonth-input"
                    type="number"
                    label="Due At Month"
                    name="collectionDueAtMonth"
                    readOnly={!inputsEnabled}
                    disabled={!inputsEnabled}
                    defaultValue={""}
                  />
                  <FieldError
                    actionResult={actionData}
                    fieldName="/collection_due_at_month"
                  />
                </FormControl>
              </>
            )}

            <SchedulingParamsBlock
              inputsEnabled={inputsEnabled}
              difficulty={showCollectionParams ? collectionDifficulty : null}
              actionData={actionData}
            />
          </Stack>
        </Collapse>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  `/app/workspace/apps/metrics`,
  ParamsSchema,
  {
    error: () => `There was an error creating the metric! Please try again!`,
  },
);
