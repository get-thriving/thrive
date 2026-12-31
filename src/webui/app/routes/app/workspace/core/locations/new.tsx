import { FormControl, InputLabel, OutlinedInput, Stack } from "@mui/material";
import type {
  ActionFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { useContext, useEffect, useRef, useState } from "react";
import { z } from "zod";
import { gpsFromForm } from "@jupiter/core/common/sub/locations/gps-from-form";
import { CheckboxAsString, parseForm } from "zodix";
import { IsKeySelect } from "@jupiter/core/common/component/is-key-select";
import { LocationDedupedBanner } from "@jupiter/core/common/sub/locations/component/location-deduped-banner";
import { LocationSearchNameField } from "@jupiter/core/common/sub/locations/component/location-search-name-field";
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
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import {
  CREATE_AND_ANOTHER_INTENT,
  createAnotherLocation,
  isCreateAndAnother,
} from "@jupiter/core/infra/create-and-another";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const CreateFormSchema = z.object({
  intent: z.string().optional(),
  name: z.string().optional(),
  isKey: CheckboxAsString,
  addressLine: z.string().optional(),
  country: z.string().optional(),
  latitude: z.string().optional(),
  longitude: z.string().optional(),
});

function emptyToNull(value: string | undefined): string | null {
  const trimmed = value?.trim() ?? "";
  return trimmed === "" ? null : trimmed;
}

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New location",
};

export async function action({ request, url }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, CreateFormSchema);

  const gps = gpsFromForm(form.latitude, form.longitude);
  if (gps.kind === "error") {
    return gps.error;
  }

  try {
    const result = await apiClient.locations.locationCreate({
      name: emptyToNull(form.name),
      is_key: form.isKey,
      address_line: emptyToNull(form.addressLine),
      country: emptyToNull(form.country),
      gps: gps.gps,
    });

    if (isCreateAndAnother(form.intent)) {
      const next = createAnotherLocation(url);
      if (!result.deduped) {
        return redirect(next);
      }
      const nextUrl = new URL(next, "http://placeholder.local");
      nextUrl.searchParams.set("deduped", "true");
      return redirect(`${nextUrl.pathname}${nextUrl.search}`);
    }

    const createdPath = `/app/workspace/core/locations/${result.new_location.ref_id}`;
    return redirect(
      result.deduped ? `${createdPath}?deduped=true` : createdPath,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function NewLocation() {
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const inputsEnabled = navigation.state === "idle";
  const [searchParams] = useSearchParams();
  const defaultName = searchParams.get("name") ?? "";
  const defaultAddressLine = searchParams.get("addressLine") ?? "";
  const defaultCountry = searchParams.get("country") ?? "";
  const defaultLatitude = searchParams.get("latitude") ?? "";
  const defaultLongitude = searchParams.get("longitude") ?? "";
  const wasDeduped = searchParams.get("deduped") === "true";
  const [addressLine, setAddressLine] = useState(defaultAddressLine);
  const [country, setCountry] = useState(defaultCountry);
  const [latitude, setLatitude] = useState(defaultLatitude);
  const [longitude, setLongitude] = useState(defaultLongitude);
  const addressLineRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    // The box is in the card's form, whose reset puts back what the address
    // gave.
    const form = addressLineRef.current!.form!;
    const handleReset = () => {
      setAddressLine(defaultAddressLine);
      setCountry(defaultCountry);
      setLatitude(defaultLatitude);
      setLongitude(defaultLongitude);
    };
    form.addEventListener("reset", handleReset);
    return () => form.removeEventListener("reset", handleReset);
  }, [defaultAddressLine, defaultCountry, defaultLatitude, defaultLongitude]);

  return (
    <EntityPanel
      kind="leaf"
      key="core/locations/new"
      fakeKey={"core/locations/new"}
      returnLocation="/app/workspace/core/locations"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      {wasDeduped && <LocationDedupedBanner />}

      <SectionCard
        title="New Location"
        actions={
          <SectionActions
            id="location-create-actions"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "location-create",
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                id: "location-create-and-another",
                text: "Create & Another",
                value: CREATE_AND_ANOTHER_INTENT,
              }),
            ]}
          />
        }
      >
        <Stack direction="row" spacing={1.25}>
          <FormControl fullWidth sx={{ flexGrow: 3 }}>
            <LocationSearchNameField
              defaultValue={defaultName}
              inputsEnabled={inputsEnabled}
              onCandidateSelected={(fields) => {
                setAddressLine(fields.addressLine);
                setCountry(fields.country);
                setLatitude(fields.latitude);
                setLongitude(fields.longitude);
              }}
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
        <FormControl fullWidth>
          <InputLabel htmlFor="addressLine-input" id="addressLine">
            Address
          </InputLabel>
          <OutlinedInput
            id="addressLine-input"
            label="Address"
            name="addressLine"
            value={addressLine}
            onChange={(event) => setAddressLine(event.target.value)}
            inputRef={addressLineRef}
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
          />
          <FieldError actionResult={actionData} fieldName="/address_line" />
        </FormControl>
        <FormControl fullWidth>
          <InputLabel htmlFor="country-input" id="country">
            Country
          </InputLabel>
          <OutlinedInput
            id="country-input"
            label="Country"
            name="country"
            value={country}
            onChange={(event) => setCountry(event.target.value)}
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            inputProps={{ maxLength: 2 }}
          />
          <FieldError actionResult={actionData} fieldName="/country" />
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
              value={latitude}
              onChange={(event) => setLatitude(event.target.value)}
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              inputProps={{ step: "any" }}
            />
            <FieldError actionResult={actionData} fieldName="/gps/latitude" />
            <FieldError actionResult={actionData} fieldName="/gps" />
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
              value={longitude}
              onChange={(event) => setLongitude(event.target.value)}
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              inputProps={{ step: "any" }}
            />
            <FieldError actionResult={actionData} fieldName="/gps/longitude" />
          </FormControl>
        </Stack>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  `/app/workspace/core/locations`,
  ParamsSchema,
  {
    error: () => `There was an error creating the location! Please try again!`,
  },
);
