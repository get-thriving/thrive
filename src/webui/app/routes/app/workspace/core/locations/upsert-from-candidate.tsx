import type { ActionFunctionArgs } from "react-router";
import { z } from "zod";
import { gpsFromForm } from "@jupiter/core/common/sub/locations/gps-from-form";
import { parseForm } from "zodix";
import { noErrorSomeData } from "@jupiter/core/infra/action-result";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const UpsertFromCandidateFormSchema = z.object({
  owner: z.string().min(1),
  name: z.string().optional(),
  addressLine: z.string().optional(),
  country: z.string().optional(),
  latitude: z.string().optional(),
  longitude: z.string().optional(),
});

function emptyToNull(value: string | undefined): string | null {
  const trimmed = value?.trim() ?? "";
  return trimmed === "" ? null : trimmed;
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, UpsertFromCandidateFormSchema);

  try {
    const gps = gpsFromForm(form.latitude, form.longitude);
    if (gps.kind === "error") {
      return gps.error;
    }
    const result = await apiClient.locations.locationLinkUpsertFromCandidate({
      owner: form.owner,
      name: emptyToNull(form.name),
      address_line: emptyToNull(form.addressLine),
      country: emptyToNull(form.country),
      gps: gps.gps,
    });

    return noErrorSomeData({ location: result.new_location });
  } catch (error) {
    return handleActionApiError(error);
  }
}
