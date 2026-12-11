const API_BASE = (import.meta.env.VITE_HEALTHCORE_API_URL || "").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status, data) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

function reportUnauthorized() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("healthcore:unauthorized"));
  }
}

export async function apiRequest(path, options = {}) {
  const { publicRequest = false, authenticated = true, headers = {}, baseURL = API_BASE, responseType, ...requestOptions } = options;
  const token = typeof window !== "undefined" ? window.localStorage.getItem("healthcore_access_token") : null;
  const isHealthCoreRequest = authenticated && !publicRequest;
  const requestHeaders = new Headers(headers);
  if (token && isHealthCoreRequest) requestHeaders.set("Authorization", `Bearer ${token}`);

  let response;
  try {
    response = await fetch(`${baseURL.replace(/\/$/, "")}${path}`, { ...requestOptions, headers: requestHeaders });
  } catch {
    throw new ApiError("We could not reach the service. Check your connection and try again.", 0, null);
  }
  if (response.status === 401 && isHealthCoreRequest) reportUnauthorized();
  if (responseType === "blob" && response.ok) return response.blob();
  let data;
  let invalidJson = false;
  if (response.status !== 204) {
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      try { data = await response.json(); }
      catch { invalidJson = true; }
    }
    else data = await response.text().catch(() => "");
  }

  if (invalidJson) throw new ApiError("The server returned an invalid response. Please try again.", response.status, null);

  if (!response.ok) {
    const message = response.status >= 500
      ? "The service is temporarily unavailable. Please try again shortly."
      : response.status === 401 ? "Please sign in again to continue."
        : response.status === 403 ? "You do not have permission to complete this action."
          : response.status === 404 ? "The requested information could not be found."
            : response.status === 429 ? "Too many requests. Please wait a moment and try again."
              : "We could not complete that request. Please check the information and try again.";
    throw new ApiError(message, response.status, data);
  }
  return data;
}

export async function apiJson(path, method, payload, options = {}) {
  return apiRequest(path, {
    ...options,
    method,
    headers: { "Content-Type": "application/json", ...options.headers },
    body: JSON.stringify(payload),
  });
}

export { API_BASE };
