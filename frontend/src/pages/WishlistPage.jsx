
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Heart,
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

export default function WishlistPage() {
  const {
    wishlistItems,
    toggleWishlist,
  } = useShopping();

  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [actionError, setActionError] = useState("");
  const [removingId, setRemovingId] = useState(null);

  useEffect(() => {
    let active = true;

    async function loadWishlist() {
      setLoading(true);
      setError(false);

      try {
        const results = await Promise.all(
          wishlistItems.map(async (item) => {
            const product = await getProductBySlug(
              item.product_slug
            );

            return {
              ...product,
              id: item.product_id,
              slug: item.product_slug,
              price: product?.price ?? item.price,
              primary_image_url:
                product?.primary_image_url ||
                item.image_url,
            };
          })
        );

        if (active) {
          setProducts(results);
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

    loadWishlist();

    return () => {
      active = false;
    };
  }, [wishlistItems]);

  async function handleRemoveWishlistItem(product) {
    try {
      setActionError("");
      setRemovingId(product.id);

      await toggleWishlist({
        product_id: product.id,
        product_slug: product.slug,
      });
    } catch (error) {
      setActionError(
        error.response?.data?.detail ||
        error.message ||
        "Unable to remove this product."
      );
    } finally {
      setRemovingId(null);
    }
  }

  if (loading) {
    return (
      <main className="shopping-page">
        <div className="shopping-loading">
          Loading your wishlist...
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="shopping-page">
        <div className="shopping-state">
          <h1>We couldn't load your wishlist</h1>

          <p>
            Please try again when your connection is available.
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
    <main className="shopping-page wishlist-page">
      <div className="shopping-page-heading">
        <span className="shopping-eyebrow">
          SAVED FOR LATER
        </span>

        <h1>Your wishlist</h1>

        <p>
          Keep the things you love close.
        </p>
      </div>

      {actionError && (
        <p
          className="shopping-feedback"
          role="alert"
        >
          {actionError}
        </p>
      )}

      {!products.length ? (
        <div className="shopping-state">
          <Heart size={38} />

          <h2>Your wishlist is empty</h2>

          <p>
            Save products here and come back to them anytime.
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
        <div className="wishlist-grid">
          {products.map((product) => {
            const image =
              product.primary_image_url ||
              product.image_url ||
              product.images?.[0]?.image_url;

            const isRemoving = removingId === product.id;

            return (
              <article
                className="wishlist-card"
                key={product.id}
              >
                <Link
                  to={`/product/${product.slug}`}
                  className="wishlist-card-image"
                >
                  {image ? (
                    <img
                      src={image}
                      alt={product.name}
                      loading="lazy"
                    />
                  ) : (
                    <span>Image unavailable</span>
                  )}
                </Link>

                <div className="wishlist-card-info">
                  <span>
                    {product.category_name || "NEXORA"}
                  </span>

                  <Link to={`/product/${product.slug}`}>
                    <h2>{product.name}</h2>
                  </Link>

                  <strong>
                    {formatPrice(product.price)}
                  </strong>

                  <div className="wishlist-card-actions">
                    <Link to={`/product/${product.slug}`}>
                      <ShoppingBag size={15} />
                      View product
                    </Link>

                    <button
                      type="button"
                      disabled={isRemoving}
                      onClick={() =>
                        handleRemoveWishlistItem(product)
                      }
                      aria-label={`Remove ${product.name} from wishlist`}
                    >
                      <Trash2 size={15} />
                      {isRemoving ? "Removing..." : "Remove"}
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </main>
  );
}
