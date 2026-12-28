
import api from "../config/api";

export async function getProductBySlug(slug) {
  const response = await api.get(
    `/products/${encodeURIComponent(slug)}`
  );

  return response.data?.product || response.data;
}
