import type { ActionFunctionArgs } from "react-router";
import { redirect } from "react-router";

import { logoutAndRedirectToLogin } from "~/routes/app/lifecycle/logout.server";

// Signing out is a post, from the account menu's form. A link here signs no
// one out: another site could otherwise sign a person out with one.
// @secureFn
export async function loader() {
  return redirect("/app/workspace");
}

// @secureFn
export async function action({ request }: ActionFunctionArgs) {
  return logoutAndRedirectToLogin(request);
}
