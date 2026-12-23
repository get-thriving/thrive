import { WidgetDimension, WidgetType } from "@jupiter/webapi-client";
import { FormControl, InputLabel } from "@mui/material";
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
  useParams,
  useSearchParams,
} from "react-router";
import { useContext, useEffect, useState } from "react";
import { z } from "zod";
import { parseForm, parseParams, parseQuery } from "zodix";
import { WidgetDimensionSelector } from "@jupiter/core/home/component/widget-dimension-selector";
import { WidgetTypeSelector } from "@jupiter/core/home/component/widget-type-selector";
import { RowAndColSelector } from "@jupiter/core/home/component/row-and-col-selector";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import {
  ActionsPosition,
  SectionCard,
} from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const ParamsSchema = z.object({
  id: z.string(),
});

const QuerySchema = z.object({
  row: z.coerce.number().optional(),
  col: z.coerce.number().optional(),
});

const CreateFormSchema = z.object({
  type: z.nativeEnum(WidgetType),
  dimension: z.nativeEnum(WidgetDimension),
  widgetRow: z.coerce.number(),
  widgetCol: z.coerce.number(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New widget",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const tab = await apiClient.home.homeTabLoad({
      ref_id: id,
      allow_archived: false,
    });

    const homeConfig = await apiClient.home.homeConfigLoad({});
    return {
      widgetConstraints: homeConfig.widget_constraints,
      tab: tab.tab,
      widgets: tab.widgets,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const result = await apiClient.home.homeWidgetCreate({
      home_tab_ref_id: id,
      the_type: form.type,
      row: form.widgetRow,
      col: form.widgetCol,
      dimension: form.dimension,
      // A new widget starts with the defaults for its type. Whatever can be
      // configured is done on the widget's own page, where we redirect to.
      properties: null,
    });

    return redirect(
      `/app/workspace/home/settings/tabs/${params.id}/widgets/${result.new_widget.ref_id}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function NewWidget() {
  const { id } = useParams();
  const loaderData = useLoaderData<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const inputsEnabled = navigation.state === "idle";
  const [searchParams] = useSearchParams();
  const [query, setQuery] = useState(parseQuery(searchParams, QuerySchema));

  const [theType, setTheType] = useState<WidgetType>(WidgetType.MOTD);

  useEffect(() => {
    setQuery(parseQuery(searchParams, QuerySchema));
  }, [searchParams]);

  return (
    <EntityPanel
      kind="leaf"
      key="home-tab-widgets/new"
      fakeKey={`home/settings/tabs/${id}/widgets/new`}
      returnLocation={`/app/workspace/home/settings/tabs/${id}`}
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="New Widget"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="widget-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "widget-create",
                text: "Create",
                value: "create",
                disabled: !inputsEnabled,
                highlight: true,
              }),
            ]}
          />
        }
      >
        <FormControl fullWidth>
          <InputLabel id="type">Type</InputLabel>
          <WidgetTypeSelector
            labelId="type"
            user={topLevelInfo.user}
            workspace={topLevelInfo.workspace}
            name="type"
            inputsEnabled={inputsEnabled}
            value={theType}
            onChange={(type) => setTheType(type)}
            target={loaderData.tab.target}
            widgetConstraints={loaderData.widgetConstraints}
          />
          <FieldError actionResult={actionData} fieldName="/type" />
        </FormControl>

        <FormControl fullWidth disabled>
          <RowAndColSelector
            namePrefix="widget"
            target={loaderData.tab.target}
            homeTab={loaderData.tab}
            widgets={loaderData.widgets}
            row={query.row ?? 0}
            col={query.col ?? 0}
            inputsEnabled={inputsEnabled}
          />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel id="dimension">Dimension</InputLabel>
          <WidgetDimensionSelector
            labelId="dimension"
            name="dimension"
            inputsEnabled={inputsEnabled}
            defaultValue={
              loaderData.widgetConstraints[theType].allowed_dimensions[
                loaderData.tab.target
              ][0]
            }
            target={loaderData.tab.target}
            widgetType={theType}
            widgetConstraints={loaderData.widgetConstraints}
          />
        </FormControl>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/home/settings",
  ParamsSchema,
  {
    notFound: () => `Could not find the tab!`,
    error: () => `There was an error creating the widget! Please try again!`,
  },
);
