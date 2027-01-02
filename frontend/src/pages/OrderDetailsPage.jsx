import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Download,
  Package,
  Truck,
} from "lucide-react";

import {
  downloadCustomerInvoice,
  getCustomerOrder,
  getCustomerOrderHistory,
} from "../services/account";

import "./AccountPages.css";


const TRACKING_STEPS = [
  "confirmed",
  "processing",
  "packed",
  "shipped",
  "out_for_delivery",
  "delivered",
];


function formatStatus(value) {
  return (value || "pending")
    .replaceAll("_", " ");
}


function formatCurrency(value, currency = "INR") {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}


export default function OrderDetailsPage() {
  const { orderId } = useParams();

  const [order, setOrder] = useState(null);
  const [history, setHistory] = useState([]);

  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState("");
  const [invoiceError, setInvoiceError] = useState("");


  useEffect(() => {
    let active = true;

    async function loadOrder() {
      setLoading(true);
      setError("");

      try {
        const [orderResponse, historyResponse] = await Promise.all([
          getCustomerOrder(orderId),
          getCustomerOrderHistory(orderId),
        ]);

        if (!active) return;

        setOrder(orderResponse?.order || orderResponse);

        const historyItems = Array.isArray(historyResponse)
          ? historyResponse
          : historyResponse?.items || [];

        setHistory(historyItems);
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "We couldn't load this order."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadOrder();

    return () => {
      active = false;
    };
  }, [orderId]);


  async function handleInvoiceDownload() {
    setDownloading(true);
    setInvoiceError("");

    try {
      const blob = await downloadCustomerInvoice(orderId);

      const fileUrl = window.URL.createObjectURL(
        new Blob([blob], { type: "application/pdf" })
      );

      const link = document.createElement("a");
      link.href = fileUrl;
      link.download = `NEXORA-${order?.order_number || orderId}-invoice.pdf`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(fileUrl);
    } catch (err) {
      setInvoiceError(
        err.response?.data?.detail ||
          "Invoice is not available yet. Please try again."
      );
    } finally {
      setDownloading(false);
    }
  }


  if (loading) {
    return (
      <main className="account-page">
        <div className="account-loading">
          Loading order...
        </div>
      </main>
    );
  }


  if (error || !order) {
    return (
      <main className="account-page">
        <div className="account-empty">
          <h1>Order unavailable</h1>
          <p>{error || "This order could not be found."}</p>
          <Link to="/account">
            Return to your account
          </Link>
        </div>
      </main>
    );
  }


  const currentStatus = String(order.status || "").toLowerCase();
  const currentStep = TRACKING_STEPS.indexOf(currentStatus);

  const terminalStatus = [
    "cancelled",
    "returned",
    "refunded",
  ].includes(currentStatus);


  return (
    <main className="account-page">
      <div className="account-container">
        <Link
          to="/account"
          className="account-back-link"
        >
          <ArrowLeft size={15} />
          Back to account
        </Link>

        <header className="account-heading">
          <span className="account-eyebrow">
            ORDER DETAILS
          </span>

          <h1>
            {order.order_number || `Order ${order.id}`}
          </h1>

          <p>
            Placed on{" "}
            {order.created_at
              ? new Date(order.created_at).toLocaleDateString("en-IN")
              : "Date unavailable"}
          </p>
        </header>

        <section className="account-panel order-tracking-panel">
          <div className="account-panel-heading">
            <h2>
              <Truck size={19} />
              Order progress
            </h2>

            <span className="order-status-label">
              {formatStatus(currentStatus)}
            </span>
          </div>

          {terminalStatus ? (
            <p className="account-order-notice">
              Current order status: {formatStatus(currentStatus)}.
            </p>
          ) : (
            <div className="order-progress">
              {TRACKING_STEPS.map((step, index) => (
                <div
                  className={`order-progress-step ${
                    currentStep >= index ? "completed" : ""
                  }`}
                  key={step}
                >
                  <span className="order-progress-dot" />
                  <span>{formatStatus(step)}</span>
                </div>
              ))}
            </div>
          )}

          {history.length > 0 && (
            <div className="order-history">
              <h3>Status history</h3>

              {history.map((event, index) => (
                <div
                  className="order-history-item"
                  key={event.id || index}
                >
                  <Package size={16} />

                  <div>
                    <strong>
                      {formatStatus(
                        event.new_status || event.status
                      )}
                    </strong>

                    {event.note && <p>{event.note}</p>}

                    {event.created_at && (
                      <span>
                        {new Date(
                          event.created_at
                        ).toLocaleString("en-IN")}
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="account-panel order-items-panel">
          <h2>Items in this order</h2>

          {(order.items || []).map((item) => (
            <article
              className="order-detail-item"
              key={item.id}
            >
              <div>
                <strong>
                  {item.product_name || item.name}
                </strong>

                {item.variant_name && (
                  <span>{item.variant_name}</span>
                )}

                <span>Quantity: {item.quantity}</span>

                {item.sku && (
                  <span>SKU: {item.sku}</span>
                )}
              </div>

              <strong>
                {formatCurrency(
                  item.line_total ??
                    Number(item.unit_price || 0) *
                      Number(item.quantity || 0),
                  order.currency || "INR"
                )}
              </strong>
            </article>
          ))}

          <div className="order-total-row">
            <span>Subtotal</span>
            <strong>
              {formatCurrency(order.subtotal, order.currency)}
            </strong>
          </div>

          <div className="order-total-row">
            <span>Shipping</span>
            <strong>
              {formatCurrency(
                order.shipping_amount,
                order.currency
              )}
            </strong>
          </div>

          {Number(order.discount_amount || 0) > 0 && (
            <div className="order-total-row">
              <span>Discount</span>
              <strong>
                −{formatCurrency(
                  order.discount_amount,
                  order.currency
                )}
              </strong>
            </div>
          )}

          {Number(order.tax_amount || 0) > 0 && (
            <div className="order-total-row">
              <span>Tax</span>
              <strong>
                {formatCurrency(
                  order.tax_amount,
                  order.currency
                )}
              </strong>
            </div>
          )}

          <div className="order-total-row">
            <span>Order total</span>
            <strong>
              {formatCurrency(
                order.total_amount,
                order.currency
              )}
            </strong>
          </div>
        </section>

        {order.shipping_address && (
          <section className="account-panel">
            <h2>Delivery address</h2>

            <p>{order.shipping_address.full_name}</p>

            <p>
              {order.shipping_address.address_line1 ||
                order.shipping_address.address_line_1}
            </p>

            {order.shipping_address.address_line2 && (
              <p>{order.shipping_address.address_line2}</p>
            )}

            <p>
              {order.shipping_address.city},{" "}
              {order.shipping_address.state}{" "}
              {order.shipping_address.postal_code}
            </p>

            <p>{order.shipping_address.country}</p>
            <p>{order.shipping_address.phone}</p>
          </section>
        )}

        <section className="account-panel">
          <h2>Invoice</h2>

          <p className="account-panel-description">
            Download the invoice for this order as a PDF.
          </p>

          {invoiceError && (
            <p className="account-error" role="alert">
              {invoiceError}
            </p>
          )}

          <button
            type="button"
            className="account-submit-button"
            onClick={handleInvoiceDownload}
            disabled={downloading || currentStatus === "pending_payment"}
          >
            <Download size={16} />
            {downloading
              ? "Preparing invoice..."
              : "Download invoice"}
          </button>
        </section>
      </div>
    </main>
  );
}
