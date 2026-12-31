// An error from the WebAPI, as the generated client throws it, for a test to
// make the fake client fail with (ADR 0027):
//
//   apiClient.docs.docCreate.mockRejectedValue(makeApiError(409, { ... }));
import { ApiError } from "@jupiter/webapi-client";

export function makeApiError(status: number, body: unknown = {}): ApiError {
  return new ApiError(
    { method: "POST", url: "/test" },
    { url: "/test", ok: false, status, statusText: `Status ${status}`, body },
    `Status ${status}`,
  );
}

// The body of the WebAPI's validation error, for one field or for the form.
export function validationErrorBody(field: string | null, msg: string) {
  return {
    detail: [{ loc: field === null ? ["body"] : ["body", field], msg }],
  };
}
