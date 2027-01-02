import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { ShoppingContext } from "./ShoppingContext";
import { getCurrentCustomer } from "../services/account";

import {
  addCustomerCartItem,
  addCustomerWishlistItem,
  clearCustomerCart,
  clearCustomerWishlist,
  getCustomerCart,
  getCustomerWishlist,
  mergeGuestCart,
  mergeGuestWishlist,
  removeCustomerCartItem,
  removeCustomerWishlistItem,
  updateCustomerCartItem,
} from "../services/shopping";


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


function writeStorage(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage can be unavailable in restricted browser environments.
  }
}


function removeStorage(key) {
  try {
    localStorage.removeItem(key);
  } catch {
    // Ignore unavailable storage.
  }
}


function normalizeCart(cart) {
  return (cart?.items || []).map((item) => ({
    product_id: item.product_id,
    product_slug: item.product_slug,
    variant_id: item.variant_id,
    quantity: Number(item.quantity || 1),

    cart_item_id: item.id,

    product_name: item.product_name,
    variant_name: item.variant_name,
    sku: item.sku,
    attributes: item.attributes || {},

    image_url: item.image_url,
    unit_price: Number(item.unit_price || 0),
    compare_at_price: item.compare_at_price,
    line_total: Number(item.line_total || 0),
    available_quantity: Number(item.available_quantity || 0),
  }));
}


function normalizeWishlist(wishlist) {
  return (wishlist?.items || []).map((item) => ({
    product_id: item.product_id,
    product_slug: item.product_slug,
    wishlist_item_id: item.id,
    product_name: item.product_name,
    price: item.price,
    image_url: item.image_url,
    is_available: item.is_available,
  }));
}


export function ShoppingProvider({ children }) {
  const [cartItems, setCartItems] = useState(() =>
    readStorage(CART_KEY)
  );

  const [wishlistItems, setWishlistItems] = useState(() =>
    readStorage(WISHLIST_KEY)
  );

  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isReady, setIsReady] = useState(false);
  const [shoppingError, setShoppingError] = useState("");

  const authenticatedRef = useRef(false);
  const syncingRef = useRef(null);


  const applyRemoteCart = useCallback((cart) => {
    setCartItems(normalizeCart(cart));
  }, []);


  const applyRemoteWishlist = useCallback((wishlist) => {
    setWishlistItems(normalizeWishlist(wishlist));
  }, []);


  const loadRemoteShopping = useCallback(async () => {
    const [cart, wishlist] = await Promise.all([
      getCustomerCart(),
      getCustomerWishlist(),
    ]);

    applyRemoteCart(cart);
    applyRemoteWishlist(wishlist);
  }, [applyRemoteCart, applyRemoteWishlist]);


  // Synchronise guest data with the currently authenticated customer.
  const syncAuthenticatedShopping = useCallback(async () => {
    if (syncingRef.current) {
      return syncingRef.current;
    }

    const task = (async () => {
      setShoppingError("");

      const authData = await getCurrentCustomer();
      const currentUser = authData?.user || authData;

      if (!currentUser?.id) {
        throw new Error("Customer authentication could not be verified.");
      }

      authenticatedRef.current = true;
      setIsAuthenticated(true);

      // Merge guest cart first. Remove its storage key only after success.
      const guestCart = readStorage(CART_KEY);

      if (guestCart.length) {
        const mergedItems = guestCart.map((item) => ({
          variant_id: item.variant_id,
          quantity: Number(item.quantity || 1),
        }));

        await mergeGuestCart(mergedItems);
        removeStorage(CART_KEY);
      }

      // Merge guest wishlist. This endpoint is idempotent.
      const guestWishlist = readStorage(WISHLIST_KEY);

      if (guestWishlist.length) {
        const productIds = [
          ...new Set(
            guestWishlist
              .map((item) => item.product_id)
              .filter(Boolean)
          ),
        ];

        if (productIds.length) {
          await mergeGuestWishlist(productIds);
        }

        removeStorage(WISHLIST_KEY);
      }

      // Always load the final authoritative customer state.
      await loadRemoteShopping();

      setShoppingError("");
      setIsReady(true);

      return currentUser;
    })();

    syncingRef.current = task;

    try {
      return await task;
    } catch (error) {
      setShoppingError(
        error.response?.data?.detail ||
        error.message ||
        "Unable to synchronise your shopping data."
      );

      throw error;
    } finally {
      syncingRef.current = null;
    }
  }, [loadRemoteShopping]);


  // Reset private customer state when logging out.
  const resetShoppingSession = useCallback(() => {
    authenticatedRef.current = false;

    setIsAuthenticated(false);
    setShoppingError("");

    const guestCart = readStorage(CART_KEY);
    const guestWishlist = readStorage(WISHLIST_KEY);

    setCartItems(guestCart);
    setWishlistItems(guestWishlist);
    setIsReady(true);
  }, []);


  // Detect existing authentication on initial application load.
  useEffect(() => {
    let active = true;

    async function initialiseShopping() {
      try {
        await syncAuthenticatedShopping();
      } catch {
        if (!active) return;

        authenticatedRef.current = false;
        setIsAuthenticated(false);

        setCartItems(readStorage(CART_KEY));
        setWishlistItems(readStorage(WISHLIST_KEY));

        setShoppingError("");
        setIsReady(true);
      }
    }

    initialiseShopping();

    return () => {
      active = false;
    };
  }, [syncAuthenticatedShopping]);


  // Only guest shopping data is written to localStorage.
  useEffect(() => {
    if (!isReady || authenticatedRef.current) return;

    writeStorage(CART_KEY, cartItems);
  }, [cartItems, isReady]);


  useEffect(() => {
    if (!isReady || authenticatedRef.current) return;

    writeStorage(WISHLIST_KEY, wishlistItems);
  }, [wishlistItems, isReady]);


  // ---------------- CART ACTIONS ----------------

  const addToCart = useCallback(async (item) => {
    if (authenticatedRef.current) {
      const cart = await addCustomerCartItem(
        item.variant_id,
        item.quantity
      );

      applyRemoteCart(cart);
      return;
    }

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
            ? {
                ...entry,
                quantity: entry.quantity + item.quantity,
              }
            : entry
        );
      }

      return [...current, item];
    });
  }, [applyRemoteCart]);


  const updateCartQuantity = useCallback(
    async (productId, variantId, quantity) => {
      const safeQuantity = Math.max(1, Number(quantity) || 1);

      if (authenticatedRef.current) {
        const item = cartItems.find(
          (entry) =>
            entry.product_id === productId &&
            entry.variant_id === variantId
        );

        if (!item?.cart_item_id) {
          throw new Error("Cart item could not be identified.");
        }

        const cart = await updateCustomerCartItem(
          item.cart_item_id,
          safeQuantity
        );

        applyRemoteCart(cart);
        return;
      }

      setCartItems((current) =>
        current.map((item) =>
          item.product_id === productId &&
          item.variant_id === variantId
            ? { ...item, quantity: safeQuantity }
            : item
        )
      );
    },
    [cartItems, applyRemoteCart]
  );


  const removeFromCart = useCallback(
    async (productId, variantId) => {
      if (authenticatedRef.current) {
        const item = cartItems.find(
          (entry) =>
            entry.product_id === productId &&
            entry.variant_id === variantId
        );

        if (!item?.cart_item_id) {
          throw new Error("Cart item could not be identified.");
        }

        const cart = await removeCustomerCartItem(
          item.cart_item_id
        );

        applyRemoteCart(cart);
        return;
      }

      setCartItems((current) =>
        current.filter(
          (item) =>
            !(
              item.product_id === productId &&
              item.variant_id === variantId
            )
        )
      );
    },
    [cartItems, applyRemoteCart]
  );


  const clearCart = useCallback(async () => {
    if (authenticatedRef.current) {
      const cart = await clearCustomerCart();
      applyRemoteCart(cart);
      return;
    }

    setCartItems([]);
  }, [applyRemoteCart]);


  // ---------------- WISHLIST ACTIONS ----------------

  const toggleWishlist = useCallback(
    async (product) => {
      const productId = product.product_id;

      if (authenticatedRef.current) {
        const exists = wishlistItems.some(
          (item) => item.product_id === productId
        );

        const wishlist = exists
          ? await removeCustomerWishlistItem(productId)
          : await addCustomerWishlistItem(productId);

        applyRemoteWishlist(wishlist);
        return;
      }

      setWishlistItems((current) => {
        const exists = current.some(
          (item) => item.product_id === productId
        );

        if (exists) {
          return current.filter(
            (item) => item.product_id !== productId
          );
        }

        return [...current, product];
      });
    },
    [wishlistItems, applyRemoteWishlist]
  );


  const isWishlisted = useCallback(
    (productId) =>
      wishlistItems.some(
        (item) => item.product_id === productId
      ),
    [wishlistItems]
  );


  const cartCount = useMemo(
    () =>
      cartItems.reduce(
        (total, item) => total + Number(item.quantity || 0),
        0
      ),
    [cartItems]
  );


  const value = {
    cartItems,
    wishlistItems,
    cartCount,

    isAuthenticated,
    isReady,
    shoppingError,

    addToCart,
    updateCartQuantity,
    removeFromCart,
    clearCart,

    toggleWishlist,
    isWishlisted,

    syncAuthenticatedShopping,
    resetShoppingSession,
  };


  return (
    <ShoppingContext.Provider value={value}>
      {children}
    </ShoppingContext.Provider>
  );
}
