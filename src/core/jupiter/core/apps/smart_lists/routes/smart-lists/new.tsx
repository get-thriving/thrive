import { NamedEntityTag } from "@jupiter/webapi-client";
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
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm } from "zodix";
import { useContext, useEffect, useRef, useState } from "react";

import { madeForInitiativeLocation } from "#/core/apps/initiatives/sub/measure/for-initiative";
import { IconSelector } from "#/core/infra/component/icon-selector";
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
import { handleActionApiError } from "#/core/infra/errors.server";
import {
  CREATE_AND_ANOTHER_INTENT,
  createAnotherLocation,
  isCreateAndAnother,
  onCreateNameKeyDown,
} from "#/core/infra/create-and-another";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const CreateFormSchema = z.object({
  intent: z.string().optional(),
  name: z.string(),
  icon: z.string().optional(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New smart list",
};

export async function action({ request, url }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const result = await apiClient.smartLists.smartListCreate({
      name: form.name,
      icon: form.icon,
    });

    const forInitiative = madeForInitiativeLocation(
      url,
      NamedEntityTag.SMART_LIST,
      result.new_smart_list.ref_id,
    );
    if (forInitiative !== null) {
      return redirect(forInitiative);
    }

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(
      `/app/workspace/apps/smart-lists/${result.new_smart_list.ref_id}`,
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
 * The form for a smart list. It is short (ADR 0029), as a todo's is: ↵ in the name
 * makes it and starts the next, ⌘↵ makes it and opens it; the optional fields are under "More fields".
 */
export default function NewSmartList() {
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
  // The form is opened to make a smart list, and starts at its name.
  const nameRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    nameRef.current?.focus({ preventScroll: true });
  }, []);

  return (
    <EntityPanel
      kind="leaf"
      key="smart-lists/new"
      fakeKey={"smart-lists/new"}
      returnLocation="/app/workspace/apps/smart-lists"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="New Smart List"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="smart-list-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "smart-list-create",
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                id: "smart-list-create-and-another",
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
            defaultValue={""}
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
            aria-controls="smart-list-create-more-fields"
            onClick={() => setMoreFields(!showMoreFields)}
          >
            {showMoreFields ? "Fewer fields" : "More fields"}
          </Button>
        </Stack>

        {/* Kept in the page when closed, so what they hold is posted. */}
        <Collapse in={showMoreFields} id="smart-list-create-more-fields">
          <Stack spacing={2} useFlexGap>
            <FormControl fullWidth>
              <InputLabel htmlFor="icon-input" id="icon">
                Icon
              </InputLabel>
              <IconSelector readOnly={!inputsEnabled} />
              <FieldError actionResult={actionData} fieldName="/icon" />
            </FormControl>
          </Stack>
        </Collapse>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/smart-lists",
  ParamsSchema,
  {
    notFound: () => `Could not find the smart list!`,
    error: () =>
      `There was an error creating the smart list! Please try again!`,
  },
);
