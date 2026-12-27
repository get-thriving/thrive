import type { Location } from "@jupiter/webapi-client";
import { Box, OutlinedInput, Stack } from "@mui/material";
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
  useSearchParams,
} from "react-router";
import { z } from "zod";
import { gpsFromForm } from "@jupiter/core/common/sub/locations/gps-from-form";
import { parseForm, parseParams } from "zodix";
import { IsKeySelect } from "@jupiter/core/common/component/is-key-select";
import { EntityLocationMapSection } from "@jupiter/core/common/sub/locations/component/entity-location-map-section";
import { LocationDedupedBanner } from "@jupiter/core/common/sub/locations/component/location-deduped-banner";
import { locationGps } from "@jupiter/core/common/sub/locations/sub/location/root";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { InlineRowField } from "@jupiter/core/infra/component/inline-row";
import type { InlineRow } from "@jupiter/core/infra/component/use-inline-row";
import { useInlineRow } from "@jupiter/core/infra/component/use-inline-row";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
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

// Each row of the inline editor (ADR 0029). The latitude and the longitude
// are one row, as one makes no sense without the other.
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("key"), isKey: z.enum(["true", "false"]) }),
  z.object({ row: z.literal("address"), addressLine: z.string() }),
  z.object({ row: z.literal("country"), country: z.string() }),
  z.object({
    row: z.literal("gps"),
    latitude: z.string(),
    longitude: z.string(),
  }),
]);

const NO_CHANGE = { should_change: false } as const;

const UpdateFormSchema = z.discriminatedUnion("intent", [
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

interface GpsValue {
  latitude: string;
  longitude: string;
}

/** Why a position would be refused, before it is sent: as the action checks. */
function gpsProblem(value: GpsValue): string | null {
  const gps = gpsFromForm(value.latitude, value.longitude);
  if (gps.kind === "gps") {
    return null;
  }
  return Object.values(gps.error.fieldErrors)[0] ?? "Not a position";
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
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again, as its title and map show it.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      let gps = null;
      if (row.row === "gps") {
        const parsed = gpsFromForm(row.latitude, row.longitude);
        if (parsed.kind === "error") {
          return parsed.error;
        }
        gps = parsed.gps;
      }
      await apiClient.locations.locationUpdate({
        ref_id: id,
        name:
          row.row === "name"
            ? { should_change: true, value: emptyToNull(row.name) }
            : NO_CHANGE,
        is_key:
          row.row === "key"
            ? { should_change: true, value: row.isKey === "true" }
            : NO_CHANGE,
        address_line:
          row.row === "address"
            ? { should_change: true, value: emptyToNull(row.addressLine) }
            : NO_CHANGE,
        country:
          row.row === "country"
            ? { should_change: true, value: emptyToNull(row.country) }
            : NO_CHANGE,
        gps:
          row.row === "gps" ? { should_change: true, value: gps } : NO_CHANGE,
      });
      return noErrorNoData();
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "archive": {
        await apiClient.locations.locationArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/locations`);
      }

      case "remove": {
        await apiClient.locations.locationRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/locations`);
      }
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
  const [searchParams] = useSearchParams();
  const inputsEnabled = navigation.state === "idle";

  const location = loaderData.location;
  const gps = locationGps(location);
  const wasDeduped = searchParams.get("deduped") === "true";
  const rowAction = `/app/workspace/core/locations/${location.ref_id}`;

  const name = useInlineRow({
    action: rowAction,
    row: "name",
    saved: location.name,
    toFields: (value: string) => ({ name: value }),
  });
  const key = useInlineRow({
    action: rowAction,
    row: "key",
    saved: location.is_key,
    toFields: (value: boolean) => ({ isKey: value ? "true" : "false" }),
  });
  const address = useInlineRow({
    action: rowAction,
    row: "address",
    saved: location.address_line ?? "",
    toFields: (value: string) => ({ addressLine: value }),
  });
  const country = useInlineRow({
    action: rowAction,
    row: "country",
    saved: location.country ?? "",
    toFields: (value: string) => ({ country: value }),
  });
  const position = useInlineRow({
    action: rowAction,
    row: "gps",
    saved: {
      latitude: gps === null ? "" : String(gps.latitude),
      longitude: gps === null ? "" : String(gps.longitude),
    } as GpsValue,
    toFields: (value: GpsValue) => ({
      latitude: value.latitude,
      longitude: value.longitude,
    }),
    validate: gpsProblem,
  });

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

      <SectionCard title={`Location ${location.name}`}>
        <InlineRowField id="name" label="Name" row={name}>
          <Stack direction="row" spacing={1.25}>
            <Box sx={{ flexGrow: 3 }}>
              <TextBox
                row={name}
                field="name"
                label="Name"
                inputsEnabled={inputsEnabled}
              />
            </Box>
            <InlineRowField id="key" label="Key" row={key} compact>
              <IsKeySelect
                name="isKey"
                value={key.value}
                inputsEnabled={inputsEnabled}
                onChange={(value) => key.commit(value)}
              />
            </InlineRowField>
          </Stack>
        </InlineRowField>
        <InlineRowField id="address" label="Address" row={address}>
          <TextBox
            row={address}
            field="addressLine"
            label="Address"
            inputsEnabled={inputsEnabled}
          />
        </InlineRowField>
        <InlineRowField id="country" label="Country" row={country}>
          <TextBox
            row={country}
            field="country"
            label="Country"
            inputsEnabled={inputsEnabled}
            maxLength={2}
          />
        </InlineRowField>
        <InlineRowField id="gps" label="Position" row={position}>
          <Stack direction="row" spacing={1.25}>
            <OutlinedInput
              id="latitude-input"
              name="latitude"
              type="number"
              fullWidth
              inputProps={{ "aria-label": "Latitude", step: "any" }}
              disabled={!inputsEnabled}
              value={position.value.latitude}
              onChange={(e) =>
                position.edit({ ...position.value, latitude: e.target.value })
              }
              onBlur={() => position.commit()}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  position.commit();
                }
              }}
            />
            <OutlinedInput
              id="longitude-input"
              name="longitude"
              type="number"
              fullWidth
              inputProps={{ "aria-label": "Longitude", step: "any" }}
              disabled={!inputsEnabled}
              value={position.value.longitude}
              onChange={(e) =>
                position.edit({ ...position.value, longitude: e.target.value })
              }
              onBlur={() => position.commit()}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  position.commit();
                }
              }}
            />
          </Stack>
        </InlineRowField>
      </SectionCard>

      <EntityLocationMapSection locations={[location]} />
    </EntityPanel>
  );
}

interface TextBoxProps {
  row: InlineRow<string>;
  field: string;
  label: string;
  inputsEnabled: boolean;
  maxLength?: number;
}

/** The text box of a row: it saves on Enter and when it loses the focus. */
function TextBox(props: TextBoxProps) {
  const { row } = props;
  return (
    <OutlinedInput
      id={`${props.field}-input`}
      name={props.field}
      inputProps={{ "aria-label": props.label, maxLength: props.maxLength }}
      fullWidth
      disabled={!props.inputsEnabled}
      value={row.value}
      onChange={(e) => row.edit(e.target.value)}
      onBlur={() => row.commit()}
      onKeyDown={(e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          row.commit();
        }
      }}
    />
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
