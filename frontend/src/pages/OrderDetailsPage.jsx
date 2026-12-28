
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Package, Truck } from "lucide-react";
import { getCustomerOrder } from "../services/account";
import "./AccountPages.css";

const TRACKING_STEPS = [
  "confirmed",
  "processing",
  "shipped",
  "out_for_delivery",
  "delivered",
];

function formatStatus(value) {
  return (value || "pending").replaceAll("_", " ");
}

export default function OrderDetailsPage() {
  const { orderId } = useParams();
  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadOrder() {
      setLoading(true);
      setError("");

      try {
        const data = await getCustomerOrder(orderId);

        if (active) {
          setOrder(data?.order || data);
        }
      } catch {
        if (active) {
          setError("We couldn't load this order.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadOrder();

    return () => {
      active = false;
    };
  }, [orderId]);

  if (loading) {
    return <main className="account-page"><div className="account-loading">Loading order...</div></main>;
  }

  if (error || !order) {
    return (
      <main className="account-page">
        <div className="account-empty">
          <h1>Order unavailable</h1>
          <p>{error || "This order could not be found."}</p>
          <Link to="/account">Return to your account</Link>
        </div>
      </main>
    );
  }

  const currentStatus = String(order.status || "").toLowerCase();
  const currentStep = TRACKING_STEPS.indexOf(currentStatus);
  const history = order.status_history || order.tracking_history || [];

  return (
    <main className="account-page">
      <div className="account-container">
        <Link to="/account" className="account-back-link">
          <ArrowLeft size={15} /> Back to account
        </Link>

        <header className="account-heading">
          <span className="account-eyebrow">ORDER DETAILS</span>
          <h1>{order.order_number || `Order ${order.id}`}</h1>
          <p>
            Placed on{" "}
            {order.created_at
              ? new Date(order.created_at).toLocaleDateString("en-IN")
              : "Date unavailable"}
          </p>
        </header>

        <section className="account-panel order-tracking-panel">
          <div className="account-panel-heading">
            <h2><Truck size={19} /> Order progress</h2>
            <span className="order-status-label">{formatStatus(currentStatus)}</span>
          </div>

          {["cancelled", "returned", "refunded"].includes(currentStatus) ? (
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
                <div className="order-history-item" key={event.id || index}>
                  <Package size={16} />
                  <div>
                    <strong>{formatStatus(event.status)}</strong>
                    {event.note && <p>{event.note}</p>}
                    {event.created_at && (
                      <span>
                        {new Date(event.created_at).toLocaleString("en-IN")}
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
            <article className="order-detail-item" key={item.id}>
              <div>
                <strong>{item.product_name || item.name}</strong>
                <span>Quantity: {item.quantity}</span>
                {item.sku && <span>SKU: {item.sku}</span>}
              </div>
              <strong>
                {new Intl.NumberFormat("en-IN", {
                  style: "currency",
                  currency: "INR",
                  maximumFractionDigits: 0,
                }).format(Number(
                    item.line_total ??
                    (Number(item.unit_price || 0) * Number(item.quantity || 0))
                ))}
              </strong>
            </article>
          ))}

          <div className="order-total-row">
            <span>Order total</span>
            <strong>
              {new Intl.NumberFormat("en-IN", {
                style: "currency",
                currency: "INR",
                maximumFractionDigits: 0,
              }).format(Number(order.total_amount || 0))}
            </strong>
          </div>
        </section>

        {order.shipping_address && (
          <section className="account-panel">
            <h2>Delivery address</h2>
            <p>{order.shipping_address.full_name}</p>
            <p>{order.shipping_address.address_line_1}</p>
            <p>
              {order.shipping_address.city},{" "}
              {order.shipping_address.state}{" "}
              {order.shipping_address.postal_code}
            </p>
          </section>
        )}
      </div>
    </main>
  );
}
