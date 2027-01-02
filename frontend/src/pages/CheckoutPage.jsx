import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  MapPin,
  Truck,
  CreditCard,
  Tag,
  ShieldCheck,
  LoaderCircle,
  AlertCircle,
  CheckCircle2,
} from "lucide-react";

import { useShopping } from "../hooks/useShopping";
import {
  getCheckoutConfig,
  getCheckoutAddresses,
  calculateCheckoutQuote,
  submitCheckoutOrder,
} from "../services/checkout";

import "./CheckoutPages.css";

function getCollection(response, key) {
  if (Array.isArray(response)) return response;
  if (Array.isArray(response?.[key])) return response[key];
  if (Array.isArray(response?.data?.[key])) return response.data[key];
  if (Array.isArray(response?.data)) return response.data;
  return [];
}

function getOptionValue(option) {
  if (typeof option === "string") return option;

  return (
    option?.code ??
    option?.id ??
    option?.value ??
    option?.method ??
    ""
  );
}

function getOptionLabel(option) {
  if (typeof option === "string") return option;

  return (
    option?.label ??
    option?.name ??
    option?.title ??
    option?.method ??
    getOptionValue(option)
  );
}

function formatCurrency(amount, currency = "INR") {
  const value = Number(amount ?? 0);

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(Number.isFinite(value) ? value : 0);
}

function getAddressText(address) {
  return [
    address.address_line1,
    address.address_line2,
    address.landmark,
    address.city,
    address.state,
    address.postal_code ?? address.pincode,
  ]
    .filter(Boolean)
    .join(", ");
}

function CheckoutPage() {
  const navigate = useNavigate();
  const { cartItems, clearCart } = useShopping();

  const [pageLoading, setPageLoading] = useState(true);
  const [config, setConfig] = useState(null);
  const [addresses, setAddresses] = useState([]);

  const [addressId, setAddressId] = useState("");
  const [shippingMethodId, setShippingMethodId] = useState("");
  const [paymentMethod, setPaymentMethod] = useState("");

  const [couponInput, setCouponInput] = useState("");
  const [appliedCoupon, setAppliedCoupon] = useState("");

  const [quote, setQuote] = useState(null);
  const [quoteLoading, setQuoteLoading] = useState(false);
  const [quoteError, setQuoteError] = useState("");

  const [placingOrder, setPlacingOrder] = useState(false);
  const [orderError, setOrderError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  const [pageError, setPageError] = useState("");

  const shippingMethods = useMemo(
    () => config?.shipping_methods ?? [],
    [config]
  );

  const paymentMethods = useMemo(
    () => config?.payment_methods ?? [],
    [config]
  );

  const currency = config?.currency || quote?.currency || "INR";

  const selectedAddress = useMemo(
    () =>
      addresses.find(
        (address) => String(address.id) === String(addressId)
      ),
    [addresses, addressId]
  );

  const hasCartItems = cartItems.length > 0;

  // Load checkout configuration and customer addresses.
  useEffect(() => {
    let isMounted = true;

    async function loadCheckout() {
      setPageLoading(true);
      setPageError("");

      try {
        const [configResponse, addressResponse] = await Promise.all([
          getCheckoutConfig(),
          getCheckoutAddresses(),
        ]);

        if (!isMounted) return;

        const checkoutConfig =
          configResponse?.config ?? configResponse?.data?.config ?? configResponse;

        const customerAddresses = getCollection(
          addressResponse,
          "addresses"
        );

        const availableShippingMethods =
          checkoutConfig?.shipping_methods ?? [];

        const availablePaymentMethods =
          checkoutConfig?.payment_methods ?? [];

        setConfig(checkoutConfig);
        setAddresses(customerAddresses);

        const defaultAddress =
          customerAddresses.find((address) => address.is_default) ??
          customerAddresses[0];

        const defaultShipping =
          availableShippingMethods.find((method) => method.is_default) ??
          availableShippingMethods[0];

        const defaultPayment =
          availablePaymentMethods.find((method) => method.is_default) ??
          availablePaymentMethods[0];

        setAddressId(defaultAddress ? String(defaultAddress.id) : "");
        setShippingMethodId(
          defaultShipping ? String(getOptionValue(defaultShipping)) : ""
        );
        setPaymentMethod(
          defaultPayment ? String(getOptionValue(defaultPayment)) : ""
        );
      } catch (error) {
        if (!isMounted) return;

        setPageError(
          error.response?.data?.detail ||
            error.response?.data?.message ||
            "We couldn't load checkout details. Please try again."
        );
      } finally {
        if (isMounted) setPageLoading(false);
      }
    }

    loadCheckout();

    return () => {
      isMounted = false;
    };
  }, []);

  // Recalculate the quote whenever checkout selections change.
  useEffect(() => {
    let isCurrentRequest = true;

    async function loadQuote() {
      setQuote(null);
      setQuoteError("");

      if (
        !hasCartItems ||
        !addressId ||
        !shippingMethodId ||
        !paymentMethod
      ) {
        setQuoteLoading(false);
        return;
      }

      setQuoteLoading(true);

      try {
        const payload = {
          items: cartItems.map((item) => ({
            product_id: item.product_id,
            variant_id: item.variant_id,
            quantity: item.quantity,
          })),
          address_id: addressId,
          shipping_method_id: shippingMethodId,
          payment_method: paymentMethod,
          coupon_code: appliedCoupon || null,
        };

        const response = await calculateCheckoutQuote(payload);

        if (!isCurrentRequest) return;

        const quoteData = response?.quote ?? response?.data?.quote ?? response;

        if (!quoteData?.id && !quoteData?.quote_id) {
          throw new Error("The server returned an invalid checkout quote.");
        }

        setQuote(quoteData);
      } catch (error) {
        if (!isCurrentRequest) return;

        setQuoteError(
          error.response?.data?.error?.message ||
            error.response?.data?.detail ||
            error.response?.data?.message ||
            error.message ||
            "We couldn't calculate your order total. Please try again."
        );
      } finally {
        if (isCurrentRequest) setQuoteLoading(false);
      }
    }

    loadQuote();

    return () => {
      isCurrentRequest = false;
    };
  }, [
    cartItems,
    hasCartItems,
    addressId,
    shippingMethodId,
    paymentMethod,
    appliedCoupon,
  ]);

  function handleApplyCoupon(event) {
    event.preventDefault();

    setQuote(null);
    setQuoteError("");
    setSuccessMessage("");
    setOrderError("");

    setAppliedCoupon(couponInput.trim());
  }

  function handleRemoveCoupon() {
    setCouponInput("");
    setAppliedCoupon("");
    setQuote(null);
    setQuoteError("");
  }

  async function handlePlaceOrder() {
    if (!quote || placingOrder || quoteLoading) return;

    setPlacingOrder(true);
    setOrderError("");
    setSuccessMessage("");

    try {
      const quoteId = quote.id ?? quote.quote_id;

      const result = await submitCheckoutOrder({
        quote_id: quoteId,
        payment_method: paymentMethod,
      });

      const checkoutUrl =
        result?.checkout_url ?? result?.payment?.checkout_url;

      if (checkoutUrl) {
        window.location.assign(checkoutUrl);
        return;
      }

      // Never treat a pending prepaid payment as a completed order.
      if (result.payment_required) {
        setSuccessMessage(
          "Your order has been created, but payment is still pending. Complete payment using the payment instructions returned by the server."
        );
        return;
      }

      // COD orders can be redirected to their order details page.
      if (
        paymentMethod?.toLowerCase() === "cod" &&
        result.id
      ) {
        clearCart();

        navigate(`/account/orders/${result.id}`, {
          replace: true,
        });

        return;
      }

      if (result.id && result.status) {
        clearCart();

        navigate(`/account/orders/${result.id}`, {
          replace: true,
        });

        return;
      }

      setSuccessMessage(
        result?.message ||
          "Your order request has been submitted. Please check your account for its status."
      );
    } catch (error) {
      setOrderError(
        error.response?.data?.error?.message ||
          error.response?.data?.detail ||
          error.response?.data?.message ||
          error.message ||
          "We couldn't place your order. Please try again."
      );
    } finally {
      setPlacingOrder(false);
    }
  }

  if (pageLoading) {
    return (
      <main className="checkout-page">
        <div className="checkout-loading">
          <LoaderCircle className="checkout-spinner" size={30} />
          <p>Preparing your checkout...</p>
        </div>
      </main>
    );
  }

  if (pageError) {
    return (
      <main className="checkout-page">
        <div className="checkout-state-card">
          <AlertCircle size={30} />
          <h2>Checkout unavailable</h2>
          <p>{pageError}</p>
          <Link to="/cart" className="checkout-primary-button">
            Return to cart
          </Link>
        </div>
      </main>
    );
  }

  if (!hasCartItems) {
    return (
      <main className="checkout-page">
        <div className="checkout-state-card">
          <CheckCircle2 size={30} />
          <h2>Your cart is empty</h2>
          <p>Add something to your cart before proceeding to checkout.</p>
          <Link to="/catalogue" className="checkout-primary-button">
            Explore products
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="checkout-page">
      <div className="checkout-container">
        <div className="checkout-heading">
          <Link to="/cart" className="checkout-back-link">
            <ArrowLeft size={16} />
            Back to cart
          </Link>

          <p className="checkout-eyebrow">NEXORA CHECKOUT</p>
          <h1>Complete your order</h1>
          <p className="checkout-subtitle">
            Review your delivery details and payment method.
          </p>
        </div>

        <div className="checkout-layout">
          <section className="checkout-main">
            {/* Delivery address */}
            <div className="checkout-section">
              <div className="checkout-section-heading">
                <div className="checkout-section-icon">
                  <MapPin size={19} />
                </div>

                <div>
                  <h2>Delivery address</h2>
                  <p>Choose where you want your order delivered.</p>
                </div>
              </div>

              {addresses.length === 0 ? (
                <div className="checkout-notice">
                  <AlertCircle size={18} />
                  <p>
                    No saved addresses were found. Add a delivery address
                    from your account before placing an order.
                  </p>
                  <Link to="/account">Manage addresses</Link>
                </div>
              ) : (
                <div className="checkout-choice-list">
                  {addresses.map((address) => (
                    <label
                      className={`checkout-choice-card ${
                        String(addressId) === String(address.id)
                          ? "is-selected"
                          : ""
                      }`}
                      key={address.id}
                    >
                      <input
                        type="radio"
                        name="delivery-address"
                        value={address.id}
                        checked={String(addressId) === String(address.id)}
                        onChange={() => {
                          setAddressId(String(address.id));
                          setSuccessMessage("");
                          setOrderError("");
                        }}
                      />

                      <span className="checkout-choice-content">
                        <span className="checkout-choice-title">
                          {address.full_name ||
                            address.name ||
                            "Delivery address"}

                          {address.is_default && (
                            <span className="checkout-default-label">
                              Default
                            </span>
                          )}
                        </span>

                        <span className="checkout-choice-description">
                          {getAddressText(address)}
                        </span>

                        {address.phone && (
                          <span className="checkout-choice-description">
                            Phone: {address.phone}
                          </span>
                        )}
                      </span>
                    </label>
                  ))}
                </div>
              )}
            </div>

            {/* Shipping method */}
            <div className="checkout-section">
              <div className="checkout-section-heading">
                <div className="checkout-section-icon">
                  <Truck size={19} />
                </div>

                <div>
                  <h2>Shipping method</h2>
                  <p>Select an available delivery option.</p>
                </div>
              </div>

              {shippingMethods.length === 0 ? (
                <div className="checkout-notice">
                  <AlertCircle size={18} />
                  <p>No shipping methods are currently available.</p>
                </div>
              ) : (
                <div className="checkout-choice-list">
                  {shippingMethods.map((method) => {
                    const value = String(getOptionValue(method));

                    return (
                      <label
                        className={`checkout-choice-card ${
                          shippingMethodId === value ? "is-selected" : ""
                        }`}
                        key={value}
                      >
                        <input
                          type="radio"
                          name="shipping-method"
                          value={value}
                          checked={shippingMethodId === value}
                          onChange={() => {
                            setShippingMethodId(value);
                            setSuccessMessage("");
                            setOrderError("");
                          }}
                        />

                        <span className="checkout-choice-content">
                          <span className="checkout-choice-title">
                            {getOptionLabel(method)}
                          </span>

                          {method.description && (
                            <span className="checkout-choice-description">
                              {method.description}
                            </span>
                          )}
                        </span>

                        {method.price != null && (
                          <span className="checkout-choice-price">
                            {formatCurrency(method.price, currency)}
                          </span>
                        )}
                      </label>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Payment method */}
            <div className="checkout-section">
              <div className="checkout-section-heading">
                <div className="checkout-section-icon">
                  <CreditCard size={19} />
                </div>

                <div>
                  <h2>Payment method</h2>
                  <p>Choose how you would like to pay.</p>
                </div>
              </div>

              {paymentMethods.length === 0 ? (
                <div className="checkout-notice">
                  <AlertCircle size={18} />
                  <p>No payment methods are currently available.</p>
                </div>
              ) : (
                <div className="checkout-choice-list">
                  {paymentMethods.map((method) => {
                    const value = String(getOptionValue(method));

                    return (
                      <label
                        className={`checkout-choice-card ${
                          paymentMethod === value ? "is-selected" : ""
                        }`}
                        key={value}
                      >
                        <input
                          type="radio"
                          name="payment-method"
                          value={value}
                          checked={paymentMethod === value}
                          onChange={() => {
                            setPaymentMethod(value);
                            setSuccessMessage("");
                            setOrderError("");
                          }}
                        />

                        <span className="checkout-choice-content">
                          <span className="checkout-choice-title">
                            {getOptionLabel(method)}
                          </span>

                          {method.description && (
                            <span className="checkout-choice-description">
                              {method.description}
                            </span>
                          )}
                        </span>
                      </label>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Coupon */}
            <div className="checkout-section">
              <div className="checkout-section-heading">
                <div className="checkout-section-icon">
                  <Tag size={19} />
                </div>

                <div>
                  <h2>Have a coupon?</h2>
                  <p>Apply a discount code to your order.</p>
                </div>
              </div>

              <form
                className="checkout-coupon-form"
                onSubmit={handleApplyCoupon}
              >
                <input
                  type="text"
                  value={couponInput}
                  onChange={(event) => setCouponInput(event.target.value)}
                  placeholder="Enter coupon code"
                  aria-label="Coupon code"
                />

                <button
                  type="submit"
                  className="checkout-secondary-button"
                  disabled={!couponInput.trim() || quoteLoading}
                >
                  Apply
                </button>
              </form>

              {appliedCoupon && (
                <div className="checkout-applied-coupon">
                  <span>
                    Coupon applied: <strong>{appliedCoupon}</strong>
                  </span>

                  <button type="button" onClick={handleRemoveCoupon}>
                    Remove
                  </button>
                </div>
              )}
            </div>
          </section>

          {/* Order summary */}
          <aside className="checkout-summary">
            <div className="checkout-summary-heading">
              <h2>Order summary</h2>
              <span>{cartItems.length} item(s)</span>
            </div>

            {selectedAddress && (
              <div className="checkout-summary-address">
                <p className="checkout-summary-label">Delivering to</p>
                <strong>
                  {selectedAddress.full_name ||
                    selectedAddress.name ||
                    "Your address"}
                </strong>
                <p>{getAddressText(selectedAddress)}</p>
              </div>
            )}

            <div className="checkout-summary-divider" />

            {quoteLoading ? (
              <div className="checkout-quote-loading">
                <LoaderCircle className="checkout-spinner" size={21} />
                <span>Calculating your total...</span>
              </div>
            ) : quote ? (
              <div className="checkout-price-list">
                <div>
                  <span>Subtotal</span>
                  <strong>
                    {formatCurrency(quote.subtotal, currency)}
                  </strong>
                </div>

                <div>
                  <span>Shipping</span>
                  <strong>
                    {formatCurrency(quote.shipping_amount, currency)}
                  </strong>
                </div>

                <div>
                  <span>Discount</span>
                  <strong className="checkout-discount">
                    -{formatCurrency(quote.discount_amount, currency)}
                  </strong>
                </div>

                <div>
                  <span>Tax</span>
                  <strong>
                    {formatCurrency(quote.tax_amount, currency)}
                  </strong>
                </div>

                <div className="checkout-total-row">
                  <span>Total</span>
                  <strong>
                    {formatCurrency(quote.total_amount, currency)}
                  </strong>
                </div>
              </div>
            ) : (
              <div className="checkout-summary-placeholder">
                {quoteError
                  ? "Your order total could not be calculated."
                  : "Select your delivery and payment options to calculate your total."}
              </div>
            )}

            {quoteError && (
              <div className="checkout-error-message">
                <AlertCircle size={17} />
                <p>{quoteError}</p>
              </div>
            )}

            {orderError && (
              <div className="checkout-error-message">
                <AlertCircle size={17} />
                <p>{orderError}</p>
              </div>
            )}

            {successMessage && (
              <div className="checkout-success-message">
                <CheckCircle2 size={17} />
                <p>{successMessage}</p>
              </div>
            )}

            <button
              type="button"
              className="checkout-primary-button checkout-place-order"
              onClick={handlePlaceOrder}
              disabled={
                !quote ||
                quoteLoading ||
                placingOrder ||
                !addressId ||
                !shippingMethodId ||
                !paymentMethod
              }
            >
              {placingOrder ? (
                <>
                  <LoaderCircle className="checkout-spinner" size={18} />
                  Processing...
                </>
              ) : (
                <>
                  Place order
                  <ArrowRight size={17} />
                </>
              )}
            </button>

            <div className="checkout-secure-note">
              <ShieldCheck size={17} />
              <span>
                Your checkout details are securely processed.
              </span>
            </div>

            <Link to="/cart" className="checkout-return-link">
              <ArrowLeft size={15} />
              Return to cart
            </Link>
          </aside>
        </div>
      </div>
    </main>
  );
}

export default CheckoutPage;
