import { Box } from "@mui/material";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { ScoreHistory } from "@jupiter/core/gamification/component/score-history";
import { ScoreOverview } from "@jupiter/core/gamification/component/score-overview";
import { StreakHistory } from "@jupiter/core/gamification/component/streak-history";
import { StreakOverview } from "@jupiter/core/gamification/component/streak-overview";
import { makeTrunkErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { ToolPanel } from "@jupiter/core/infra/component/layout/tool-panel";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

export const handle = {
  displayType: DisplayType.TOOL,
  label: "Gamification",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const result = await apiClient.users.userLoad({});

  return {
    userScoreOverview: result.user_score_overview,
    userScoreHistory: result.user_score_history,
    userStreakOverview: result.user_streak_overview,
    userStreakHistory: result.user_streak_history,
  };
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function Gamification() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <EntityPanel
      kind="trunk"
      key={"gamification"}
      returnLocation="/app/workspace"
    >
      <ToolPanel>
        {loaderData.userStreakOverview && loaderData.userStreakHistory && (
          <SectionCard title="🔥 Streaks" lends={false}>
            <Box
              sx={{
                display: "flex",
                flexWrap: "wrap",
                gap: "28px 32px",
                padding: "12px 4px",
              }}
            >
              <Box sx={{ flex: "1 1 200px" }}>
                <StreakOverview overview={loaderData.userStreakOverview} />
              </Box>
              <StreakHistory
                overview={loaderData.userStreakOverview}
                history={loaderData.userStreakHistory}
              />
            </Box>
          </SectionCard>
        )}
        {loaderData.userScoreOverview && (
          <SectionCard title="💪 Scores Overview" lends={false}>
            <ScoreOverview scoreOverview={loaderData.userScoreOverview} />
          </SectionCard>
        )}
        {loaderData.userScoreHistory && (
          <SectionCard title="💪 Scores History" lends={false}>
            <ScoreHistory scoreHistory={loaderData.userScoreHistory} />
          </SectionCard>
        )}
      </ToolPanel>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () =>
    `There was an error displaying gamification information! Please try again!`,
});
