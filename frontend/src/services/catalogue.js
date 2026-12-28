
import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
  },
});

export async function getCatalogueProducts(params = {}) {
  const response = await api.get("/products", { params });
  return response.data;
}

export async function getCatalogueCategories() {
  const response = await api.get("/categories");
  return response.data;
}
