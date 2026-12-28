
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Minus,
  Plus,
  ShoppingBag,
  Trash2,
} from "lucide-react";

import { getProductBySlug } from "../services/shopping";
import { useShopping } from "../hooks/useShopping";

import "./ShoppingPages.css";

function formatPrice(value) {
  if (value === null || value === undefined || value === "") {
    return "Price unavailable";
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(value));
}

export default function CartPage() {
  const {
    cartItems,
    updateCartQuantity,
    removeFromCart,
  } = useShopping();

  const [resolvedItems, setResolvedItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadCartProducts() {
      setLoading(true);
      setError(false);

      try {
        const results = await Promise.all(
          cartItems.map(async (item) => {
            const product = await getProductBySlug(item.product_slug);

            const variant = (product?.variants || []).find(
              (entry) =>
                String(entry.id) === String(item.variant_id)
            );

            return {
              item,
              product,
              variant,
            };
          })
        );

        if (active) {
          setResolvedItems(results);
        }
      } catch {
        if (active) {
          setError(true);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadCartProducts();

    return () => {
      active = false;
    };
  }, [cartItems]);

  const subtotal = useMemo(() => {
    return resolvedItems.reduce((total, entry) => {
      const price = Number(
        entry.variant?.price ?? entry.product?.price
      );

      if (!Number.isFinite(price)) {
        return total;
      }

      return total + price * entry.item.quantity;
    }, 0);
  }, [resolvedItems]);

  if (loading) {
    return (
      <main className="shopping-page">
        <div className="shopping-loading">
          Loading your shopping bag...
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="shopping-page">
        <div className="shopping-state">
          <h1>We couldn't load your bag</h1>

          <p>
            Please check your connection and try again.
          </p>

          <button
            type="button"
            className="shopping-primary-button"
            onClick={() => window.location.reload()}
          >
            Try again
          </button>
        </div>
      </main>
    );
  }

  return (
    <main className="shopping-page cart-page">
      <div className="shopping-page-heading">
        <span className="shopping-eyebrow">
          YOUR SELECTION
        </span>

        <h1>Shopping bag</h1>

        <p>
          {cartItems.length
            ? `${cartItems.length} different items in your bag`
            : "Your bag is waiting for something special."}
        </p>
      </div>

      {!resolvedItems.length ? (
        <div className="shopping-state">
          <ShoppingBag size={38} />

          <h2>Your bag is empty</h2>

          <p>
            Explore our collections and find something you love.
          </p>

          <Link
            to="/collections"
            className="shopping-primary-button"
          >
            Explore collections
            <ArrowRight size={16} />
          </Link>
        </div>
      ) : (
        <div className="cart-layout">
          <div className="cart-items">
            {resolvedItems.map(({ item, product, variant }) => {
              const image =
                product.primary_image_url ||
                product.image_url ||
                product.images?.[0]?.image_url;

              const price = Number(
                variant?.price ?? product.price
              );

              const stock = Number(
                variant?.stock_quantity ?? 0
              );

              const available =
                product.is_active !== false &&
                variant?.is_active !== false &&
                stock > 0;

              const variantLabel =
                variant?.name ||
                variant?.label ||
                Object.values(
                  variant?.attributes || {}
                ).join(" / ");

              return (
                <article
                  className="cart-item"
                  key={`${item.product_id}-${item.variant_id}`}
                >
                  <Link
                    to={`/product/${product.slug}`}
                    className="cart-item-image"
                  >
                    {image ? (
                      <img
                        src={image}
                        alt={product.name}
                      />
                    ) : (
                      <span>Image unavailable</span>
                    )}
                  </Link>

                  <div className="cart-item-details">
                    <span>
                      {product.category_name || "NEXORA"}
                    </span>

                    <Link to={`/product/${product.slug}`}>
                      <h2>{product.name}</h2>
                    </Link>

                    {variantLabel && (
                      <p>{variantLabel}</p>
                    )}

                    <strong>{formatPrice(price)}</strong>

                    {!available && (
                      <p className="cart-warning">
                        This option is currently unavailable.
                      </p>
                    )}

                    <div className="cart-item-controls">
                      <div className="quantity-control">
                        <button
                          type="button"
                          aria-label="Decrease quantity"
                          disabled={item.quantity <= 1}
                          onClick={() =>
                            updateCartQuantity(
                              item.product_id,
                              item.variant_id,
                              item.quantity - 1
                            )
                          }
                        >
                          <Minus size={14} />
                        </button>

                        <span>{item.quantity}</span>

                        <button
                          type="button"
                          aria-label="Increase quantity"
                          disabled={
                            !available ||
                            item.quantity >= stock
                          }
                          onClick={() =>
                            updateCartQuantity(
                              item.product_id,
                              item.variant_id,
                              item.quantity + 1
                            )
                          }
                        >
                          <Plus size={14} />
                        </button>
                      </div>

                      <button
                        type="button"
                        className="cart-remove-button"
                        onClick={() =>
                          removeFromCart(
                            item.product_id,
                            item.variant_id
                          )
                        }
                      >
                        <Trash2 size={15} />
                        Remove
                      </button>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>

          <aside className="cart-summary">
            <h2>Order summary</h2>

            <div className="cart-summary-row">
              <span>Subtotal</span>
              <strong>{formatPrice(subtotal)}</strong>
            </div>

            <div className="cart-summary-row">
              <span>Shipping</span>
              <span>Calculated at checkout</span>
            </div>

            <div className="cart-summary-total">
              <span>Subtotal</span>
              <strong>{formatPrice(subtotal)}</strong>
            </div>

            <p>
              Final shipping, applicable taxes and discounts
              will be calculated during checkout.
            </p>

            {/* Checkout will be implemented in Phase 09. */}
            <button
              type="button"
              className="shopping-primary-button cart-checkout-button"
              disabled
              title="Checkout will be available in Phase 09"
            >
              Checkout coming soon
            </button>

            <Link
              to="/collections"
              className="cart-continue-link"
            >
              Continue shopping
            </Link>
          </aside>
        </div>
      )}
    </main>
  );
}
