import { Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useActionData, useLoaderData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import { aDateToDate } from "@jupiter/core/common/adate";
import { timestampToDate } from "@jupiter/core/common/timestamp";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import {
  InlineTextRow,
  needsText,
} from "@jupiter/core/infra/component/inline-text-row";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";
import { deviceKind } from "@jupiter/core/users/sub/device/device-name";

const ParamsSchema = z.object({
  id: z.string(),
});

// Its one row, the name (ADR 0029).
const RowFormSchema = z.object({
  intent: z.literal("row"),
  row: z.literal("name"),
  name: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Device"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.users.deviceLoad({ ref_id: id });

    return {
      device: result.device,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const row = await parseForm(request, RowFormSchema);

  // A row stays on the page, which loads again, as its title shows the name.
  try {
    await apiClient.users.deviceRename({ ref_id: id, name: row.name });
    return noErrorNoData();
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function DeviceEdit() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const device = loaderData.device;

  return (
    <EntityPanel
      kind="leaf"
      key={`account/devices/${device.ref_id}`}
      fakeKey={`account/devices/${device.ref_id}`}
      returnLocation="/app/workspace/account"
      inputsEnabled={inputsEnabled}
    >
      <SectionCard title={`Device: ${device.name}`}>
        <GlobalError actionResult={actionData} />

        <InlineTextRow
          action={`/app/workspace/account/devices/${device.ref_id}`}
          row="name"
          field="name"
          label="Name"
          saved={device.name}
          inputsEnabled={inputsEnabled}
          validate={needsText("A device needs a name")}
        />

        <Stack spacing={1}>
          <Typography variant="body2">{deviceKind(device)}</Typography>
          <Typography variant="body2">
            First used{" "}
            {timestampToDate(device.created_time).toLocaleString(
              DateTime.DATE_MED,
            )}
          </Typography>
          <Typography variant="body2">
            Last used{" "}
            {aDateToDate(device.last_seen_on).toLocaleString(DateTime.DATE_MED)}
          </Typography>
        </Stack>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/account",
  ParamsSchema,
  {
    notFound: (params) => `Could not find device ${params.id}!`,
    error: () => `There was an error loading the device! Please try again!`,
  },
);
