import { useState } from "react";
import {
  LayoutDashboard,
  ShoppingBag,
  Package,
  Boxes,
  Users,
  RotateCcw,
  Settings,
  Menu,
  X,
  LogOut,
  ExternalLink,
} from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { logoutCustomer } from "../../services/account";

const navigation = [
  {
    label: "Overview",
    path: "/admin",
    icon: LayoutDashboard,
    end: true,
  },
  {
    label: "Orders",
    path: "/admin/orders",
    icon: ShoppingBag,
  },
  {
    label: "Products",
    path: "/admin/products",
    icon: Package,
  },
  {
    label: "Inventory",
    path: "/admin/inventory",
    icon: Boxes,
  },
  {
    label: "Customers",
    path: "/admin/customers",
    icon: Users,
  },
  {
    label: "Returns & Refunds",
    path: "/admin/returns",
    icon: RotateCcw,
  },
  {
    label: "Store Settings",
    path: "/admin/settings",
    icon: Settings,
  },
];

export default function AdminLayout({ user }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const navigate = useNavigate();

  async function handleLogout() {
    if (loggingOut) return;

    setLoggingOut(true);

    try {
      await logoutCustomer();
    } finally {
      navigate("/admin/login", { replace: true });
      window.location.reload();
    }
  }

  return (
    <div className="admin-shell">
      {sidebarOpen && (
        <button
          className="admin-sidebar-backdrop"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`admin-sidebar ${
          sidebarOpen ? "admin-sidebar-open" : ""
        }`}
      >
        <div className="admin-brand">
          <span className="admin-brand-icon">N.</span>

          <div>
            <strong>NEXORA</strong>
            <small>ADMIN CONSOLE</small>
          </div>

          <button
            className="admin-mobile-close"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={19} />
          </button>
        </div>

        <div className="admin-nav-label">WORKSPACE</div>

        <nav className="admin-navigation">
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.end}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `admin-nav-link ${
                    isActive ? "admin-nav-active" : ""
                  }`
                }
              >
                <Icon size={18} strokeWidth={1.8} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="admin-sidebar-bottom">
          <a
            className="admin-store-link"
            href="/"
            target="_blank"
            rel="noreferrer"
          >
            <ExternalLink size={17} />
            View storefront
          </a>

          <button
            className="admin-logout"
            onClick={handleLogout}
            disabled={loggingOut}
          >
            <LogOut size={17} />
            {loggingOut ? "Signing out..." : "Sign out"}
          </button>
        </div>
      </aside>

      <div className="admin-main">
        <header className="admin-topbar">
          <button
            className="admin-mobile-menu"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open navigation"
          >
            <Menu size={21} />
          </button>

          <div className="admin-topbar-heading">
            <span>MANAGEMENT</span>
            <strong>Admin Workspace</strong>
          </div>

          <div className="admin-topbar-user">
            <div className="admin-avatar">
              {(user?.full_name || "A")
                .trim()
                .charAt(0)
                .toUpperCase()}
            </div>

            <div>
              <strong>{user?.full_name || "Administrator"}</strong>
              <span>Administrator</span>
            </div>
          </div>
        </header>

        <main className="admin-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
