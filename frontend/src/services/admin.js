
import api from "../config/api";

export async function getAdminDashboardOverview() {
  const response = await api.get("/admin/dashboard/overview");
  return response.data;
}

export async function getAdminProfile() {
  const response = await api.get("/admin/profile");
  return response.data;
}
