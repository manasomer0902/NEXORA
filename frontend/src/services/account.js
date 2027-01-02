import api from "../config/api";

export async function loginCustomer(credentials) {
  const response = await api.post("/auth/login", credentials);
  return response.data;
}

export async function loginAdmin(credentials) {
  const response = await api.post("/auth/admin/login", credentials);
  return response.data;
}

export async function registerCustomer(details) {
  const response = await api.post("/auth/register", details);
  return response.data;
}

export async function logoutCustomer() {
  const response = await api.post("/auth/logout");
  return response.data;
}

export async function getCurrentCustomer() {
  const response = await api.get("/auth/me");
  return response.data;
}

export async function updateCustomerProfile(details) {
  const response = await api.patch("/users/me", details);
  return response.data;
}

export async function getCustomerAddresses() {
  const response = await api.get("/users/me/addresses");
  return response.data;
}

export async function createCustomerAddress(details) {
  const response = await api.post("/users/me/addresses", details);
  return response.data;
}

export async function updateCustomerAddress(addressId, details) {
  const response = await api.patch(
    `/users/me/addresses/${addressId}`,
    details
  );
  return response.data;
}

export async function deleteCustomerAddress(addressId) {
  const response = await api.delete(
    `/users/me/addresses/${addressId}`
  );
  return response.data;
}

export async function getCustomerOrders(params = {}) {
  const response = await api.get("/users/me/orders", { params });
  return response.data;
}

export async function getCustomerOrder(orderId) {
  const response = await api.get(`/users/me/orders/${orderId}`);
  return response.data;
}

export async function getCustomerOrderHistory(orderId) {
  const response = await api.get(
    `/users/me/orders/${orderId}/history`
  );
  return response.data;
}

export async function downloadCustomerInvoice(orderId) {
  const response = await api.get(
    `/users/me/orders/${orderId}/invoice`,
    {
      responseType: "blob",
    }
  );

  return response.data;
}
