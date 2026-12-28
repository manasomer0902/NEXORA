import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import { ShoppingContext } from "./ShoppingContext";

const CART_KEY = "nexora_guest_cart";
const WISHLIST_KEY = "nexora_guest_wishlist";

function readStorage(key) {
  try {
    const value = JSON.parse(localStorage.getItem(key) || "[]");
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}

export function ShoppingProvider({ children }) {
  const [cartItems, setCartItems] = useState(() => readStorage(CART_KEY));
  const [wishlistItems, setWishlistItems] = useState(() =>
    readStorage(WISHLIST_KEY)
  );

  useEffect(() => {
    localStorage.setItem(CART_KEY, JSON.stringify(cartItems));
  }, [cartItems]);

  useEffect(() => {
    localStorage.setItem(WISHLIST_KEY, JSON.stringify(wishlistItems));
  }, [wishlistItems]);

  const addToCart = useCallback((item) => {
    setCartItems((current) => {
      const existing = current.find(
        (entry) =>
          entry.product_id === item.product_id &&
          entry.variant_id === item.variant_id
      );

      if (existing) {
        return current.map((entry) =>
          entry.product_id === item.product_id &&
          entry.variant_id === item.variant_id
            ? { ...entry, quantity: entry.quantity + item.quantity }
            : entry
        );
      }

      return [...current, item];
    });
  }, []);

  const updateCartQuantity = useCallback(
    (productId, variantId, quantity) => {
      const safeQuantity = Math.max(1, Number(quantity) || 1);

      setCartItems((current) =>
        current.map((item) =>
          item.product_id === productId &&
          item.variant_id === variantId
            ? { ...item, quantity: safeQuantity }
            : item
        )
      );
    },
    []
  );

  const removeFromCart = useCallback((productId, variantId) => {
    setCartItems((current) =>
      current.filter(
        (item) =>
          !(
            item.product_id === productId &&
            item.variant_id === variantId
          )
      )
    );
  }, []);

  const clearCart = useCallback(() => {
    setCartItems([]);
  }, []);

  const toggleWishlist = useCallback((product) => {
    setWishlistItems((current) => {
      const exists = current.some(
        (item) => item.product_id === product.product_id
      );

      if (exists) {
        return current.filter(
          (item) => item.product_id !== product.product_id
        );
      }

      return [...current, product];
    });
  }, []);

  const isWishlisted = useCallback(
    (productId) =>
      wishlistItems.some((item) => item.product_id === productId),
    [wishlistItems]
  );

  const cartCount = useMemo(
    () => cartItems.reduce((total, item) => total + item.quantity, 0),
    [cartItems]
  );

  const value = {
    cartItems,
    wishlistItems,
    cartCount,
    addToCart,
    updateCartQuantity,
    removeFromCart,
    clearCart,
    toggleWishlist,
    isWishlisted,
  };

  return (
    <ShoppingContext.Provider value={value}>
      {children}
    </ShoppingContext.Provider>
  );
}
