import api from "../config/api";

export async function getProductBySlug(slug) {
  const response = await api.get(
    `/products/${encodeURIComponent(slug)}`
  );

  return response.data?.product || response.data;
}

// ---------------- CART ----------------

export async function getCustomerCart() {
  const response = await api.get("/cart");
  return response.data.cart;
}

export async function addCustomerCartItem(variantId, quantity) {
  const response = await api.post("/cart/items", {
    variant_id: variantId,
    quantity,
  });

  return response.data.cart;
}

export async function updateCustomerCartItem(itemId, quantity) {
  const response = await api.patch(
    `/cart/items/${itemId}`,
    { quantity }
  );

  return response.data.cart;
}

export async function removeCustomerCartItem(itemId) {
  const response = await api.delete(`/cart/items/${itemId}`);
  return response.data.cart;
}

export async function clearCustomerCart() {
  const response = await api.delete("/cart");
  return response.data.cart;
}

export async function mergeGuestCart(items) {
  const response = await api.post("/cart/merge", { items });
  return response.data.cart;
}

// ---------------- WISHLIST ----------------

export async function getCustomerWishlist() {
  const response = await api.get("/wishlist");
  return response.data.wishlist;
}

export async function addCustomerWishlistItem(productId) {
  const response = await api.post(
    `/wishlist/items/${productId}`
  );

  return response.data.wishlist;
}

export async function removeCustomerWishlistItem(productId) {
  const response = await api.delete(
    `/wishlist/items/${productId}`
  );

  return response.data.wishlist;
}

export async function clearCustomerWishlist() {
  const response = await api.delete("/wishlist");
  return response.data.wishlist;
}

export async function mergeGuestWishlist(productIds) {
  const response = await api.post("/wishlist/merge", {
    product_ids: productIds,
  });

  return response.data.wishlist;
}
