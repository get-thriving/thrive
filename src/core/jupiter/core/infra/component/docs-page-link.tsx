import { Link } from "@mui/material";
import type { PropsWithChildren } from "react";
import { useContext } from "react";

import { ServiceLinksContext } from "#/core/infra/service-links-context";

interface DocsPageLinkProps {
  /** The path of the page in the docs, such as `concepts/habits`. */
  page: string;
}

/**
 * A link to a page of the docs in the middle of some text. It opens on its own,
 * so what was filled in on the page it is on stays. `DocsHelp` is the button.
 */
export function DocsPageLink(props: PropsWithChildren<DocsPageLinkProps>) {
  const serviceLinks = useContext(ServiceLinksContext);

  return (
    <Link
      href={new URL(props.page, serviceLinks.docsUrl).toString()}
      target="_blank"
      rel="noopener"
    >
      {props.children}
    </Link>
  );
}
