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

  const response = await fetch(`${baseURL.replace(/\/$/, "")}${path}`, { ...requestOptions, headers: requestHeaders });
  if (responseType === "blob" && response.ok) return response.blob();
  let data;
  if (response.status !== 204) {
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) data = await response.json().catch(() => ({}));
    else data = await response.text().catch(() => "");
  }

  if (!response.ok) {
    if (response.status === 401 && isHealthCoreRequest) reportUnauthorized();
    const detail = typeof data === "string" ? data : data?.error?.message || data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).join(", ")
      : typeof detail === "object" && detail !== null
        ? detail.message || "Request failed"
        : detail || `Request failed (${response.status})`;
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
