import type { MetricEntry } from "@jupiter/webapi-client";
import { styled } from "@mui/material";
import { useTheme } from "@mui/material/styles";
import { ResponsiveLine } from "@nivo/line";

import { aDateToDate } from "#/core/common/adate";

interface MetricGraphProps {
  sortedMetricEntries: MetricEntry[];
}

/** The values of a metric over time, or nothing when it has no entries. */
export function MetricGraph({ sortedMetricEntries }: MetricGraphProps) {
  const theme = useTheme();
  const nivoTheme = {
    axis: {
      ticks: {
        text: { fill: theme.palette.text.secondary },
      },
      legend: {
        text: { fill: theme.palette.text.primary },
      },
    },
    legends: {
      text: { fill: theme.palette.text.primary },
    },
    tooltip: {
      container: {
        background: theme.palette.background.paper,
        color: theme.palette.text.primary,
      },
    },
  };

  if (sortedMetricEntries.length === 0) {
    return null;
  }

  const entriesForGraph = sortedMetricEntries.map((e) => ({
    x: aDateToDate(e.collection_time).toFormat("yyyy-MM-dd"),
    y: e.value,
    refId: e.ref_id,
  }));
  const graphMaxValue = Math.max(...entriesForGraph.map((e) => e.y)) * 1.35;

  return (
    <MetricGraphDiv>
      <ResponsiveLine
        theme={nivoTheme}
        curve="monotoneX"
        xScale={{
          type: "time",
          format: "%Y-%m-%d",
          useUTC: false,
          precision: "day",
        }}
        xFormat="time:%Y-%m-%d"
        yScale={{
          type: "linear",
          nice: true,
          min: 0,
          max: graphMaxValue,
        }}
        axisBottom={{
          format: "'%y-%b-%d",
          tickValues: 7,
        }}
        pointSize={4}
        pointBorderWidth={1}
        pointBorderColor={{
          from: "color",
          modifiers: [["darker", 0.3]],
        }}
        margin={{ top: 20, right: 10, bottom: 50, left: 50 }}
        useMesh={true}
        enableSlices={false}
        data={[
          {
            id: "metricValue",
            data: entriesForGraph,
          },
        ]}
      />
    </MetricGraphDiv>
  );
}

const MetricGraphDiv = styled("div")`
  height: 300px;
`;
