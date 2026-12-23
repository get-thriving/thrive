import {
  FormControl,
  FormControlLabel,
  InputLabel,
  OutlinedInput,
  Switch,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useParams,
} from "react-router";
import { z } from "zod";
import { CheckboxAsString, parseForm, parseParams } from "zodix";
import { useContext } from "react";

import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  SectionCard,
  ActionsPosition,
} from "#/core/infra/component/section-card";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { handleActionApiError } from "#/core/infra/errors.server";
import {
  CREATE_AND_ANOTHER_INTENT,
  createAnotherLocation,
  isCreateAndAnother,
} from "#/core/infra/create-and-another";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({
  id: z.string(),
});

const CreateFormSchema = z.object({
  intent: z.string().optional(),
  name: z.string(),
  isDone: CheckboxAsString,
  url: z
    .string()
    .transform((s) => (s === "" ? undefined : s))
    .optional(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New item",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  const result = await apiClient.smartLists.smartListLoad({
    ref_id: id,
    include_item_tags_and_notes: false,
    allow_archived: true,
    allow_archived_items: false,
    allow_archived_tags: false,
  });

  return {
    smartList: result.smart_list,
  };
}

export async function action({ request, url, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const response = await apiClient.smartLists.smartListItemCreate({
      smart_list_ref_id: id,
      name: form.name,
      is_done: form.isDone,
      url: form.url,
    });

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(
      `/app/workspace/apps/smart-lists/${id}/${response.new_smart_list_item.ref_id}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function NewSmartListItem() {
  const { id } = useParams();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const inputsEnabled = navigation.state === "idle";

  return (
    <EntityPanel
      kind="leaf"
      key={`smart-list-${id}/new`}
      fakeKey={`smart-list-${id}/new`}
      returnLocation={`/app/workspace/apps/smart-lists/${id}`}
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="New Smart List Item"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="smart-list-item-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "smart-list-item-create",
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                id: "smart-list-item-create-and-another",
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
            defaultValue={""}
          />

          <FieldError actionResult={actionData} fieldName="/name" />
        </FormControl>

        <FormControl fullWidth>
          <FormControlLabel
            control={
              <Switch
                name="isDone"
                readOnly={!inputsEnabled}
                disabled={!inputsEnabled}
              />
            }
            label="Is Done"
          />
          <FieldError actionResult={actionData} fieldName="/is_done" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel htmlFor="url-input" id="url">
            Url [Optional]
          </InputLabel>
          <OutlinedInput
            id="url-input"
            label="Url"
            name="url"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
          />
          <FieldError actionResult={actionData} fieldName="/url" />
        </FormControl>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params) => `/app/workspace/apps/smart-lists/${params.id}`,
  ParamsSchema,
  {
    notFound: () => `Could not find the smart list item!`,
    error: () =>
      `There was an error creating the smart list item! Please try again!`,
  },
);
