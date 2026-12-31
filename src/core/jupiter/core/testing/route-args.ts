// The arguments React Router gives a loader or an action, for calling one
// directly in a test (ADR 0027):
//
//   const response = await loader(loaderArgs("/app/workspace/chores/1", { id: "1" }));
//   const result = await action(actionArgs("/app/workspace/chores/1", { intent: "archive" }, { id: "1" }));
import type { ActionFunctionArgs, LoaderFunctionArgs } from "react-router";

const ORIGIN = "http://localhost";

export function loaderArgs(
  path: string,
  params: Record<string, string> = {},
): LoaderFunctionArgs {
  return {
    request: new Request(new URL(path, ORIGIN)),
    url: new URL(path, ORIGIN),
    params,
    context: {},
    pattern: path,
  } as unknown as LoaderFunctionArgs;
}

export function actionArgs(
  path: string,
  form: Record<string, string | string[]>,
  params: Record<string, string> = {},
): ActionFunctionArgs {
  // URL-encoded, as a browser posts a form with no file, so that an empty
  // field is posted in every test environment (happy-dom's FormData drops one).
  const body = new URLSearchParams();
  for (const [name, value] of Object.entries(form)) {
    for (const each of Array.isArray(value) ? value : [value]) {
      body.append(name, each);
    }
  }
  return {
    request: new Request(new URL(path, ORIGIN), { method: "POST", body }),
    url: new URL(path, ORIGIN),
    params,
    context: {},
    pattern: path,
  } as unknown as ActionFunctionArgs;
}
