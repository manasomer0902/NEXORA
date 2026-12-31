import "./AdminDashboard.css";

import { useCallback, useEffect, useState } from "react";
import {
  ArrowUpRight,
  ShoppingBag,
  Users,
  Package,
  IndianRupee,
  Clock3,
  AlertTriangle,
  RefreshCw,
} from "lucide-react";
import { Link } from "react-router-dom";
import { getAdminDashboardOverview } from "../../services/admin";

const currency = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});

const dateFormat = new Intl.DateTimeFormat("en-IN", {
  day: "2-digit",
  month: "short",
  year: "numeric",
});

function MetricCard({ title, value, detail, icon: Icon }) {
  return (
    <article className="admin-metric-card">
      <div className="admin-metric-top">
        <span>{title}</span>
        <div className="admin-metric-icon">
          <Icon size={19} />
        </div>
      </div>
      <strong className="admin-metric-value">{value}</strong>
      <span className="admin-metric-detail">{detail}</span>
    </article>
  );
}

function statusLabel(value) {
  return String(value || "")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function AdminDashboardPage() {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await getAdminDashboardOverview();
      setDashboard(response?.data || null);
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
        "Dashboard information could not be loaded."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  if (loading && !dashboard) {
    return (
      <div className="admin-page-state">
        <div className="admin-spinner" />
        <p>Loading your business overview...</p>
      </div>
    );
  }

  if (error && !dashboard) {
    return (
      <div className="admin-error-panel">
        <AlertTriangle size={22} />
        <h2>Unable to load dashboard</h2>
        <p>{error}</p>
        <button onClick={loadDashboard}>
          <RefreshCw size={16} /> Try again
        </button>
      </div>
    );
  }

  const metrics = dashboard?.metrics || {};
  const recentOrders = dashboard?.recent_orders || [];
  const orderStatuses = dashboard?.order_statuses || {};

  const cards = [
    {
      title: "Paid revenue",
      value: currency.format(metrics.paid_revenue || 0),
      detail: "Recorded successful payments",
      icon: IndianRupee,
    },
    {
      title: "Total orders",
      value: metrics.total_orders ?? 0,
      detail: "All recorded orders",
      icon: ShoppingBag,
    },
    {
      title: "Customers",
      value: metrics.total_customers ?? 0,
      detail: "Registered customer accounts",
      icon: Users,
    },
    {
      title: "Active products",
      value: metrics.active_products ?? 0,
      detail: "Currently active catalogue items",
      icon: Package,
    },
  ];

  return (
    <div className="admin-dashboard">
      <section className="admin-page-heading">
        <div>
          <span className="admin-eyebrow">BUSINESS OVERVIEW</span>
          <h1>Dashboard</h1>
          <p>A clear view of your NEXORA store operations.</p>
        </div>

        <button
          className="admin-refresh-button"
          onClick={loadDashboard}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh data
        </button>
      </section>

      {error && <div className="admin-inline-error">{error}</div>}

      <section className="admin-metrics-grid">
        {cards.map((card) => (
          <MetricCard key={card.title} {...card} />
        ))}
      </section>

      <section className="admin-secondary-grid">
        <article className="admin-summary-card">
          <div className="admin-card-heading">
            <div>
              <span className="admin-eyebrow">OPERATIONS</span>
              <h2>Store snapshot</h2>
            </div>
          </div>

          <div className="admin-summary-row">
            <span>Active categories</span>
            <strong>{metrics.active_categories ?? 0}</strong>
          </div>

          <div className="admin-summary-row">
            <span>Orders requiring attention</span>
            <strong>{metrics.pending_orders ?? 0}</strong>
          </div>

          <div className="admin-summary-row">
            <span>Low-stock variants</span>
            <strong className={metrics.low_stock_count ? "admin-warning-text" : ""}>
              {metrics.low_stock_count ?? 0}
            </strong>
          </div>

          <div className="admin-summary-row">
            <span>Order statuses recorded</span>
            <strong>{Object.keys(orderStatuses).length}</strong>
          </div>
        </article>

        <article className="admin-summary-card">
          <div className="admin-card-heading">
            <div>
              <span className="admin-eyebrow">ORDER FLOW</span>
              <h2>Status distribution</h2>
            </div>
          </div>

          {Object.entries(orderStatuses).length ? (
            Object.entries(orderStatuses).map(([status, count]) => (
              <div className="admin-status-row" key={status}>
                <span>{statusLabel(status)}</span>
                <strong>{count}</strong>
              </div>
            ))
          ) : (
            <div className="admin-empty-state">
              No order activity has been recorded yet.
            </div>
          )}
        </article>
      </section>

      <section className="admin-recent-card">
        <div className="admin-card-heading">
          <div>
            <span className="admin-eyebrow">LATEST ACTIVITY</span>
            <h2>Recent orders</h2>
          </div>
          <Link to="/admin/orders" className="admin-text-link">
            View orders <ArrowUpRight size={16} />
          </Link>
        </div>

        {recentOrders.length ? (
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Customer</th>
                  <th>Date</th>
                  <th>Amount</th>
                  <th>Payment</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {recentOrders.map((order) => (
                  <tr key={order.id}>
                    <td className="admin-order-number">
                      {order.order_number}
                    </td>
                    <td>{order.customer_name}</td>
                    <td>
                      {dateFormat.format(new Date(order.created_at))}
                    </td>
                    <td>{currency.format(order.total_amount)}</td>
                    <td>
                      <span className={`admin-pill admin-pill-${order.payment_status}`}>
                        {statusLabel(order.payment_status)}
                      </span>
                    </td>
                    <td>
                      <span className={`admin-pill admin-pill-${order.status}`}>
                        {statusLabel(order.status)}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="admin-empty-state">
            <Clock3 size={22} />
            <p>Your recent orders will appear here.</p>
          </div>
        )}
      </section>
    </div>
  );
}
