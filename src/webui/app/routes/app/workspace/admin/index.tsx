import { redirect } from "react-router";

// Going to the admin pages themselves goes to the first of their places.
export async function loader() {
  return redirect("/app/workspace/admin/users");
}

export default function AdminIndex() {
  return null;
}
