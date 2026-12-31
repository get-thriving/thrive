import { UserAuthMethod } from "@jupiter/webapi-client";

/** What a way of signing in is called to the person who uses it. */
export function authMethodName(method: UserAuthMethod): string {
  switch (method) {
    case UserAuthMethod.LOCAL:
      return "Email and password";
    case UserAuthMethod.GOOGLE:
      return "Google";
    case UserAuthMethod.APPLE:
      return "Apple";
  }
}
