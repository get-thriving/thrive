/** What came of asking to get our pushes. */
export type PushSubscribed =
  // The address as the WebAPI takes it: the channel, and how to reach the device.
  | { outcome: "subscribed"; pushAddress: string }
  // They closed the question with no answer, or answered no.
  | { outcome: "not-allowed" }
  | { outcome: "failed" };
