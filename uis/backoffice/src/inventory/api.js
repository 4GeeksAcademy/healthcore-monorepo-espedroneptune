import { apiJson, apiRequest } from "../auth/api.js";

export function getInventoryProducts() {
  return apiRequest("/inventory/products");
}

export function getInventoryProduct(supplyId) {
  return apiRequest(`/inventory/products/${encodeURIComponent(supplyId)}`);
}

export function createSupplyDelivery(payload) {
  return apiJson("/inventory/orders/inbound", "POST", payload);
}

export function createSupplyConsumption(payload) {
  return apiJson("/inventory/orders/outbound", "POST", payload);
}

export function getInventoryOrders() {
  return apiRequest("/inventory/orders");
}

export function getInventoryErrorMessage(error) {
  const detail = error?.data?.detail || error?.data?.error?.message;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail.map((issue) => {
      const field = Array.isArray(issue?.loc) ? issue.loc.at(-1) : "field";
      return `${String(field).replaceAll("_", " ")}: ${issue?.msg || "is invalid"}`;
    });
    if (messages.length) return messages.join("; ");
  }
  return error?.message || "The inventory request could not be completed. Please try again.";
}
