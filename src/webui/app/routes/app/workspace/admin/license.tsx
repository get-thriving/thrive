import { Typography } from "@mui/material";
import { z } from "zod";
import { makeBranchErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";

export const handle = {
  displayType: DisplayType.BRANCH,
  label: "License",
};

export default function AdminLicense() {
  return (
    <EntityPanel
      kind="branch"
      key="admin/license"
      sectionsPanelId="admin-license"
      returnLocation="/app/workspace/admin"
    >
      <Typography id="admin-license-placeholder" variant="body1">
        License management is coming.
      </Typography>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/admin",
  z.object({}),
  {
    error: () => `There was an error loading the license! Please try again!`,
  },
);
