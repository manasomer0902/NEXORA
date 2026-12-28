import api from "../config/api";

export async function getStorefrontHome() {
  const response = await api.get("/storefront/homepage");
  return response.data;
}

export async function subscribeToNewsletter(email) {
  const response = await api.post("/newsletter/subscribe", { email });
  return response.data;
}
