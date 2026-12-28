
import api from "../config/api";

export async function getCheckoutConfig() {
  const response = await api.get("/checkout/config");
  return response.data;
}

export async function getCheckoutAddresses() {
  const response = await api.get("/users/me/addresses");
  return response.data;
}

export async function calculateCheckoutQuote(payload) {
  const response = await api.post("/checkout/quote", payload);
  return response.data;
}

export async function submitCheckoutOrder(payload) {
  const response = await api.post("/checkout/orders", payload);
  return response.data;
}
