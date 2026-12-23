import type { Location } from "@jupiter/webapi-client";
import { FormControl, InputLabel, OutlinedInput, Stack } from "@mui/material";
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
import { useContext } from "react";
import { z } from "zod";
import { gpsFromForm } from "@jupiter/core/common/sub/locations/gps-from-form";
import { CheckboxAsString, parseForm, parseParams } from "zodix";
import { IsKeySelect } from "@jupiter/core/common/component/is-key-select";
import { EntityLocationMapSection } from "@jupiter/core/common/sub/locations/component/entity-location-map-section";
import { LocationDedupedBanner } from "@jupiter/core/common/sub/locations/component/location-deduped-banner";
import { locationGps } from "@jupiter/core/common/sub/locations/sub/location/root";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import {
  ActionSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    name: z.string().optional(),
    isKey: CheckboxAsString,
    addressLine: z.string().optional(),
    country: z.string().optional(),
    latitude: z.string().optional(),
    longitude: z.string().optional(),
  }),
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
]);

function emptyToNull(value: string | undefined): string | null {
  const trimmed = value?.trim() ?? "";
  return trimmed === "" ? null : trimmed;
}

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Location"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.locations.locationLoad({
      ref_id: id,
      allow_archived: true,
    });

    return {
      location: result.location as Location,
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
        const gps = gpsFromForm(form.latitude, form.longitude);
        if (gps.kind === "error") {
          return gps.error;
        }

        await apiClient.locations.locationUpdate({
          ref_id: id,
          name: {
            should_change: true,
            value: emptyToNull(form.name),
          },
          is_key: {
            should_change: true,
            value: form.isKey,
          },
          address_line: {
            should_change: true,
            value: emptyToNull(form.addressLine),
          },
          country: {
            should_change: true,
            value: emptyToNull(form.country),
          },
          gps: {
            should_change: true,
            value: gps.gps,
          },
        });

        return redirect(`/app/workspace/core/locations/${id}`);
      }

      case "archive": {
        await apiClient.locations.locationArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/locations/${id}`);
      }

      case "remove": {
        await apiClient.locations.locationRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/locations`);
      }

      default:
        throw new Response("Bad Intent", { status: 500 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function LocationDetail() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const inputsEnabled = navigation.state === "idle";

  const location = loaderData.location;
  const gps = locationGps(location);
  const wasDeduped = searchParams.get("deduped") === "true";

  return (
    <EntityPanel
      kind="leaf"
      key={`core/locations/${location.ref_id}`}
      fakeKey={`core/locations/${location.ref_id}`}
      returnLocation="/app/workspace/core/locations"
      inputsEnabled={inputsEnabled}
      showArchiveAndRemoveButton
      entityArchived={location.archived}
    >
      <GlobalError actionResult={actionData} />
      {wasDeduped && <LocationDedupedBanner />}

      <SectionCard
        title={`Location ${location.name}`}
        actions={
          <SectionActions
            id={`location-${location.ref_id}-actions`}
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "location-update",
                text: "Update",
                value: "update",
                highlight: true,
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
              defaultValue={location.name}
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
            />
            <FieldError actionResult={actionData} fieldName="/name/value" />
            <FieldError actionResult={actionData} fieldName="/name" />
          </FormControl>
          <FormControl sx={{ flexGrow: 1 }}>
            <IsKeySelect
              name="isKey"
              defaultValue={location.is_key}
              inputsEnabled={inputsEnabled}
            />
            <FieldError actionResult={actionData} fieldName="/is_key/value" />
            <FieldError actionResult={actionData} fieldName="/is_key" />
          </FormControl>
        </Stack>
        <FormControl fullWidth>
          <InputLabel htmlFor="addressLine-input" id="addressLine">
            Address
          </InputLabel>
          <OutlinedInput
            id="addressLine-input"
            label="Address"
            name="addressLine"
            defaultValue={location.address_line ?? ""}
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
          />
          <FieldError
            actionResult={actionData}
            fieldName="/address_line/value"
          />
        </FormControl>
        <FormControl fullWidth>
          <InputLabel htmlFor="country-input" id="country">
            Country
          </InputLabel>
          <OutlinedInput
            id="country-input"
            label="Country"
            name="country"
            defaultValue={location.country ?? ""}
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            inputProps={{ maxLength: 2 }}
          />
          <FieldError actionResult={actionData} fieldName="/country/value" />
        </FormControl>
        <Stack direction="row" spacing={1.25}>
          <FormControl fullWidth>
            <InputLabel htmlFor="latitude-input" id="latitude">
              Latitude
            </InputLabel>
            <OutlinedInput
              id="latitude-input"
              label="Latitude"
              name="latitude"
              type="number"
              defaultValue={gps?.latitude ?? ""}
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              inputProps={{ step: "any" }}
            />
            <FieldError actionResult={actionData} fieldName="/gps/value" />
          </FormControl>
          <FormControl fullWidth>
            <InputLabel htmlFor="longitude-input" id="longitude">
              Longitude
            </InputLabel>
            <OutlinedInput
              id="longitude-input"
              label="Longitude"
              name="longitude"
              type="number"
              defaultValue={gps?.longitude ?? ""}
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              inputProps={{ step: "any" }}
            />
          </FormControl>
        </Stack>

        <input name="id" type="hidden" value={id ?? location.ref_id} />
      </SectionCard>

      <EntityLocationMapSection locations={[location]} />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  `/app/workspace/core/locations`,
  ParamsSchema,
  {
    notFound: (params) => `Could not find location #${params.id}!`,
    error: (params) =>
      `There was an error loading location #${params.id}! Please try again!`,
  },
);
