
import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  Heart,
  Minus,
  Plus,
  ShoppingBag,
  ShieldCheck,
  Truck,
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

export default function ProductPage() {
  const { slug } = useParams();
  const { addToCart, toggleWishlist, isWishlisted } = useShopping();

  const [product, setProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [selectedVariantId, setSelectedVariantId] = useState("");
  const [quantity, setQuantity] = useState(1);
  const [activeImage, setActiveImage] = useState(0);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;

    async function loadProduct() {
      setLoading(true);
      setError(false);
      setProduct(null);
      setMessage("");

      try {
        const data = await getProductBySlug(slug);

        if (!active) return;

        setProduct(data);
        const variants = data?.variants || [];

        if (variants.length) {
          setSelectedVariantId(String(variants[0].id));
        }
      } catch {
        if (active) setError(true);
      } finally {
        if (active) setLoading(false);
      }
    }

    loadProduct();

    return () => {
      active = false;
    };
  }, [slug]);

  const variants = useMemo(
    () => product?.variants || [],
    [product?.variants]
  );

  const selectedVariant = useMemo(
    () =>
      variants.find(
        (variant) => String(variant.id) === selectedVariantId
      ),
    [variants, selectedVariantId]
  );

  const images = useMemo(() => {
    const productImages = (product?.images || [])
      .map((image) =>
        typeof image === "string" ? image : image.image_url
      )
      .filter(Boolean);

    if (product?.primary_image_url) {
      return [
        product.primary_image_url,
        ...productImages.filter(
          (image) => image !== product.primary_image_url
        ),
      ];
    }

    if (product?.image_url) {
      return [
        product.image_url,
        ...productImages.filter(
          (image) => image !== product.image_url
        ),
      ];
    }

    return productImages;
  }, [product]);

  const price = selectedVariant?.price ?? product?.price;
  const comparePrice =
    selectedVariant?.compare_at_price ?? product?.compare_at_price;

  const stock = Number(
    selectedVariant?.stock_quantity ?? product?.stock_quantity ?? 0
  );

  const available =
    product?.is_active !== false &&
    selectedVariant?.is_active !== false &&
    stock > 0;

  const wishlisted = product ? isWishlisted(product.id) : false;

  async function handleAddToCart() {
    if (!product || !selectedVariant || !available) return;

    try {
      setMessage("");

      await addToCart({
        product_id: product.id,
        product_slug: product.slug,
        variant_id: selectedVariant.id,
        quantity,
      });

      setMessage("Added to your shopping bag.");
    } catch (error) {
      setMessage(
        error.response?.data?.detail ||
        error.message ||
        "Unable to add this product to your bag."
      );
    }
  }

  async function handleWishlist() {
    if (!product) return;

    try {
      setMessage("");

      await toggleWishlist({
        product_id: product.id,
        product_slug: product.slug,
      });

      setMessage(
        wishlisted
          ? "Removed from your wishlist."
          : "Added to your wishlist."
      );
    } catch (error) {
      setMessage(
        error.response?.data?.detail ||
        error.message ||
        "Unable to update your wishlist."
      );
    }
  }

  if (loading) {
    return (
      <main className="shopping-page">
        <div className="shopping-loading">
          Loading product details...
        </div>
      </main>
    );
  }

  if (error || !product) {
    return (
      <main className="shopping-page">
        <div className="shopping-state">
          <h1>Product unavailable</h1>
          <p>
            We couldn't load this product. It may not be available yet.
          </p>
          <Link className="shopping-primary-button" to="/collections">
            Explore collections
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="shopping-page product-detail-page">
      <div className="shopping-breadcrumb">
        <Link to="/">Home</Link>
        <ArrowRight size={13} />
        <Link to="/collections">Collections</Link>
        <ArrowRight size={13} />
        <span>{product.name}</span>
      </div>

      <section className="product-detail-grid">
        <div className="product-gallery">
          <div className="product-main-image">
            {images.length ? (
              <img
                src={images[activeImage]}
                alt={product.name}
              />
            ) : (
              <div className="shopping-image-placeholder">
                Product image unavailable
              </div>
            )}
          </div>

          {images.length > 1 && (
            <div className="product-thumbnail-list">
              {images.map((image, index) => (
                <button
                  type="button"
                  key={`${image}-${index}`}
                  className={
                    activeImage === index ? "active" : ""
                  }
                  onClick={() => setActiveImage(index)}
                  aria-label={`View product image ${index + 1}`}
                >
                  <img src={image} alt="" />
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="product-detail-info">
          <span className="shopping-eyebrow">
            {product.category_name || "NEXORA COLLECTION"}
          </span>

          <h1>{product.name}</h1>

          {product.brand && (
            <p className="product-brand">{product.brand}</p>
          )}

          <div className="product-detail-price">
            <strong>{formatPrice(price)}</strong>

            {Number(comparePrice) > Number(price) && (
              <del>{formatPrice(comparePrice)}</del>
            )}
          </div>

          {product.description && (
            <div className="product-description">
              {product.description}
            </div>
          )}

          {variants.length > 0 && (
            <div className="product-variant-section">
              <h3>Choose your option</h3>

              <div className="product-variant-list">
                {variants.map((variant) => {
                  const label =
                    variant.name ||
                    variant.label ||
                    Object.values(variant.attributes || {}).join(" / ") ||
                    variant.sku ||
                    `Option ${variant.id}`;

                  return (
                    <button
                      type="button"
                      key={variant.id}
                      className={
                        selectedVariantId === String(variant.id)
                          ? "selected"
                          : ""
                      }
                      onClick={() => {
                        setSelectedVariantId(String(variant.id));
                        setQuantity(1);
                        setMessage("");
                      }}
                      disabled={variant.is_active === false}
                    >
                      {label}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          <div className="product-stock-status">
            <span className={available ? "in-stock" : "out-stock"}>
              {available ? "In stock" : "Currently unavailable"}
            </span>

            {available && stock > 0 && (
              <span>{stock} available</span>
            )}
          </div>

          <div className="product-purchase-actions">
            <div className="quantity-control">
              <button
                type="button"
                aria-label="Decrease quantity"
                onClick={() =>
                  setQuantity((value) => Math.max(1, value - 1))
                }
                disabled={quantity <= 1}
              >
                <Minus size={15} />
              </button>

              <span>{quantity}</span>

              <button
                type="button"
                aria-label="Increase quantity"
                onClick={() =>
                  setQuantity((value) =>
                    Math.min(Math.max(1, stock), value + 1)
                  )
                }
                disabled={!available || quantity >= stock}
              >
                <Plus size={15} />
              </button>
            </div>

            <button
              type="button"
              className="shopping-primary-button add-cart-button"
              onClick={handleAddToCart}
              disabled={!available || !selectedVariant}
            >
              <ShoppingBag size={17} />
              Add to bag
            </button>

            <button
              type="button"
              className={`wishlist-action ${
                wishlisted ? "wishlisted" : ""
              }`}
              onClick={handleWishlist}
              aria-label={
                wishlisted
                  ? "Remove from wishlist"
                  : "Add to wishlist"
              }
            >
              <Heart size={19} fill={wishlisted ? "currentColor" : "none"} />
            </button>
          </div>

          {message && (
            <p className="shopping-feedback" role="status">
              {message}
            </p>
          )}

          <div className="product-service-notes">
            <div>
              <Truck size={19} />
              <span>Delivery information available at checkout.</span>
            </div>
            <div>
              <ShieldCheck size={19} />
              <span>Secure shopping experience.</span>
            </div>
          </div>

          <Link to="/collections" className="back-to-collection">
            <ArrowLeft size={15} />
            Continue exploring
          </Link>
        </div>
      </section>
    </main>
  );
}
