import type { RouteConfigEntry } from "@react-router/dev/routes";
import { relative } from "@react-router/dev/routes";

// Every module path below is relative to this file, which is why the app owns
// its route modules instead of them living in the service that mounts it.
const { route } = relative(import.meta.dirname);

/**
 * Where this app's pages sit is up to the service mounting them, so the paths
 * here are relative to whatever the caller nests them under. Route ids are
 * named rather than derived: for a module outside the service's app directory
 * the derived id is an absolute path, which would end up in the client
 * manifest.
 */
export const initiativesRoutes: RouteConfigEntry[] = [
  route("initiatives", "routes/initiatives.tsx", { id: "apps/initiatives" }, [
    route(":id", "routes/initiatives/$id.tsx", { id: "apps/initiatives/$id" }, [
      route("measures/new", "routes/initiatives/$id/measures/new.tsx", {
        id: "apps/initiatives/$id/measures/new",
      }),
      route(
        "measures/:measureId",
        "routes/initiatives/$id/measures/$measureId.tsx",
        { id: "apps/initiatives/$id/measures/$measureId" },
      ),
    ]),
    route("add", "routes/initiatives/add.tsx", { id: "apps/initiatives/add" }),
    route("new", "routes/initiatives/new.tsx", { id: "apps/initiatives/new" }),
  ]),
];
