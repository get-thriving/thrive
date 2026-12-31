import { Alert, Button, Stack, Typography } from "@mui/material";
import type { ChangeEvent } from "react";
import { useState } from "react";
import { useFetcher } from "react-router";

import type { ActionResult } from "#/core/infra/action-result";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { useHydrated } from "#/core/infra/component/use-hidrated";
import { MAX_LICENSE_FILE_BYTES } from "#/core/licensing/license-file";

interface LicenseUploadProps {
  inputsEnabled: boolean;
}

/**
 * Lets an admin choose a license file, which goes to the closest route's action
 * as an `upload` with the file's content as its `token`.
 *
 * The file is read in the browser, and what is sent is its text: a license is a
 * few hundred characters, and the WebAPI checks it.
 */
export function LicenseUpload(props: LicenseUploadProps) {
  const fetcher = useFetcher<ActionResult<unknown>>();
  const hydrated = useHydrated();
  const [clientError, setClientError] = useState<string | null>(null);

  const busy = fetcher.state !== "idle";
  // A file chosen before hydration would go nowhere: nothing listens yet.
  const canChoose = hydrated && props.inputsEnabled && !busy;

  async function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    // So that choosing the same file again still counts as a change.
    input.value = "";
    if (file === undefined) {
      return;
    }

    setClientError(null);
    if (file.size > MAX_LICENSE_FILE_BYTES) {
      setClientError("That is not a license file: it is too big.");
      return;
    }

    const token = (await file.text()).trim();
    const formData = new FormData();
    formData.set("intent", "upload");
    formData.set("token", token);
    await fetcher.submit(formData, { method: "post" });
  }

  return (
    <Stack spacing={2}>
      <Stack spacing={1} sx={{ alignItems: "flex-start" }}>
        <Button component="label" variant="outlined" disabled={!canChoose}>
          {busy ? "Uploading…" : "Choose a license file"}
          <input
            id="license-file"
            type="file"
            hidden
            accept=".thrive-license,text/plain"
            onChange={handleChange}
          />
        </Button>
        <Typography variant="caption">
          The file you got when you bought the license. It replaces the licenses
          it covers, and a renewal that has not started yet waits for its day.
        </Typography>
      </Stack>
      {clientError !== null && (
        <Alert id="license-upload-error" severity="error">
          {clientError}
        </Alert>
      )}
      {/* What the last file got is not news once the next one is on its way. */}
      {fetcher.state === "idle" && (
        <>
          <GlobalError actionResult={fetcher.data} />
          {/* A file that isn't shaped like a license is refused as a bad value
              of `token`, before its signature is looked at. */}
          <FieldError actionResult={fetcher.data} fieldName="/token" />
        </>
      )}
    </Stack>
  );
}
