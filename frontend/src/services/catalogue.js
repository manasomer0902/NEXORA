import api from "../config/api";

export async function getCatalogueProducts(params = {}) {
  const response = await api.get("/products", { params });
  return response.data;
}

export async function getCatalogueCategories() {
  const response = await api.get("/categories");
  return response.data;
}
