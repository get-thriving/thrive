import { UserRole } from "@jupiter/webapi-client";

export function userRoleName(role: UserRole): string {
  switch (role) {
    case UserRole.ADMIN:
      return "Admin";
    case UserRole.STANDARD:
      return "Standard";
  }
}
