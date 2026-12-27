import LaunchIcon from "@mui/icons-material/Launch";
import { useContext } from "react";

import type { ActionDesc } from "#/core/infra/component/section-actions";
import {
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

interface EntityPageLinkProps {
  id: string;
  /** What the entity is, as the link reads. */
  text: string;
  /** The entity's own page. */
  link: string;
  /** More of the section's actions, ahead of the link. */
  actions?: Array<ActionDesc>;
  inputsEnabled?: boolean;
}

/**
 * The actions of an entity's editor shown on another entity's page (ADR
 * 0029): its rows save on the entity's own page, and this opens that page.
 */
export function EntityPageLink(props: EntityPageLinkProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  return (
    <SectionActions
      id={props.id}
      topLevelInfo={topLevelInfo}
      inputsEnabled={props.inputsEnabled ?? true}
      actions={props.actions ?? []}
      extraActions={[
        NavSingle({
          text: props.text,
          link: props.link,
          icon: <LaunchIcon />,
        }),
      ]}
    />
  );
}
