/**
 * One small wrapper around fetch().
 *
 * - `credentials: "include"` sends the session cookie.
 * - It turns a non-2xx answer into a JavaScript Error with the server message,
 *   so pages can show the real reason instead of a blank screen.
 */
export async function api(path, options = {}) {
  const response = await fetch(path, {
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const detail = data?.detail;
    const message = typeof detail === "string" ? detail : "Request failed. Please try again.";
    throw new Error(message);
  }
  return data;
}

export const PROFILE_LABELS = {
  over_trusting: "Over-trusting",
  balanced: "Balanced",
  under_trusting: "Under-trusting",
  uncertain: "Uncertain",
};

export const SEVERITY_LABELS = {
  urgent: "Urgent — get help now",
  see_doctor_soon: "See a doctor soon",
  routine: "General information",
};
