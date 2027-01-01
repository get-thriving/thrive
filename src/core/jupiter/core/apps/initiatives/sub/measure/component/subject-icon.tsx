import { NamedEntityTag } from "@jupiter/webapi-client";
import {
  BarChart,
  FlagOutlined,
  FormatListBulleted,
  LocalFireDepartmentOutlined,
  Repeat,
} from "@mui/icons-material";
import type { SvgIconProps } from "@mui/material";

import type { InitiativeSubjectTag } from "#/core/apps/initiatives/sub/measure/subject";

const ICONS = {
  [NamedEntityTag.METRIC]: BarChart,
  [NamedEntityTag.SMART_LIST]: FormatListBulleted,
  [NamedEntityTag.BIG_PLAN]: FlagOutlined,
  [NamedEntityTag.HABIT]: LocalFireDepartmentOutlined,
  [NamedEntityTag.CHORE]: Repeat,
};

/** The icon of a kind of thing, which is the one its app has on the rail. */
export function InitiativeSubjectIcon(
  props: { tag: InitiativeSubjectTag } & SvgIconProps,
) {
  const { tag, ...rest } = props;
  const Icon = ICONS[tag];
  return <Icon fontSize="small" {...rest} />;
}
