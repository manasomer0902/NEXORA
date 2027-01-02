import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  MapPin,
  Package,
  Plus,
  Save,
  Trash2,
  UserRound,
  Pencil,
  X,
} from "lucide-react";

import {
  createCustomerAddress,
  deleteCustomerAddress,
  getCustomerAddresses,
  getCustomerOrders,
  updateCustomerAddress,
  updateCustomerProfile,
} from "../services/account";

import "./AccountPages.css";


const EMPTY_ADDRESS = {
  full_name: "",
  phone: "",
  address_line_1: "",
  address_line_2: "",
  landmark: "",
  city: "",
  state: "",
  postal_code: "",
  country: "India",
  is_default: false,
};


function formatCurrency(value) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}


function normalizeAddress(address) {
  return {
    id: address.id,
    full_name: address.full_name || "",
    phone: address.phone || "",
    address_line_1:
      address.address_line1 || address.address_line_1 || "",
    address_line_2:
      address.address_line2 || address.address_line_2 || "",
    landmark: address.landmark || "",
    city: address.city || "",
    state: address.state || "",
    postal_code:
      address.postal_code || address.pincode || "",
    country: address.country || "India",
    is_default: Boolean(address.is_default),
  };
}


function addressPayload(address) {
  return {
    full_name: address.full_name.trim(),
    phone: address.phone.trim(),
    address_line1: address.address_line_1.trim(),
    address_line2: address.address_line_2.trim() || null,
    landmark: address.landmark.trim() || null,
    city: address.city.trim(),
    state: address.state.trim(),
    postal_code: address.postal_code.trim(),
    country: address.country.trim() || "India",
    is_default: Boolean(address.is_default),
  };
}


export default function AccountPage({ user, onLogout, onRefresh }) {
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState("profile");

  const [profile, setProfile] = useState({
    full_name: user?.full_name || "",
    phone: user?.phone || "",
  });

  const [addresses, setAddresses] = useState([]);
  const [orders, setOrders] = useState([]);

  const [addressForm, setAddressForm] = useState(EMPTY_ADDRESS);
  const [editingAddressId, setEditingAddressId] = useState(null);
  const [showAddressForm, setShowAddressForm] = useState(false);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    setProfile({
      full_name: user?.full_name || "",
      phone: user?.phone || "",
    });
  }, [user?.full_name, user?.phone]);


  useEffect(() => {
    let active = true;

    async function loadAccountData() {
      setLoading(true);
      setError("");

      try {
        const [addressResponse, orderResponse] = await Promise.all([
          getCustomerAddresses(),
          getCustomerOrders({ page: 1, page_size: 10 }),
        ]);

        if (!active) return;

        const addressItems = Array.isArray(addressResponse)
          ? addressResponse
          : addressResponse?.addresses ||
            addressResponse?.items ||
            [];

        const orderItems = Array.isArray(orderResponse)
          ? orderResponse
          : orderResponse?.items ||
            orderResponse?.orders ||
            [];

        setAddresses(addressItems.map(normalizeAddress));
        setOrders(orderItems);
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "We couldn't load all your account information."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadAccountData();

    return () => {
      active = false;
    };
  }, []);


  async function saveProfile(event) {
    event.preventDefault();

    setSaving(true);
    setMessage("");
    setError("");

    try {
      await updateCustomerProfile({
        full_name: profile.full_name.trim(),
        phone: profile.phone.trim() || null,
      });

      await onRefresh();

      setProfile({
        full_name: profile.full_name.trim(),
        phone: profile.phone.trim(),
      });

      setMessage("Your profile has been updated.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to update your profile."
      );
    } finally {
      setSaving(false);
    }
  }


  function startAddingAddress() {
    setEditingAddressId(null);
    setAddressForm(EMPTY_ADDRESS);
    setShowAddressForm(true);
    setMessage("");
    setError("");
  }


  function startEditingAddress(address) {
    setEditingAddressId(address.id);
    setAddressForm(normalizeAddress(address));
    setShowAddressForm(true);
    setMessage("");
    setError("");
  }


  function cancelAddressForm() {
    setShowAddressForm(false);
    setEditingAddressId(null);
    setAddressForm(EMPTY_ADDRESS);
  }


  async function saveAddress(event) {
    event.preventDefault();

    setSaving(true);
    setMessage("");
    setError("");

    try {
      const payload = addressPayload(addressForm);

      if (editingAddressId) {
        await updateCustomerAddress(editingAddressId, payload);
      } else {
        await createCustomerAddress(payload);
      }

      const response = await getCustomerAddresses();

      const items = Array.isArray(response)
        ? response
        : response?.addresses || response?.items || [];

      setAddresses(items.map(normalizeAddress));

      cancelAddressForm();

      setMessage(
        editingAddressId
          ? "Your address has been updated."
          : "Your address has been saved."
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to save this address."
      );
    } finally {
      setSaving(false);
    }
  }


  async function removeAddress(addressId) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this saved address?"
    );

    if (!confirmed) return;

    setError("");
    setMessage("");

    try {
      await deleteCustomerAddress(addressId);

      const response = await getCustomerAddresses();

      const items = Array.isArray(response)
        ? response
        : response?.addresses || response?.items || [];

      setAddresses(items.map(normalizeAddress));
      setMessage("Address removed.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to remove this address."
      );
    }
  }


  async function handleLogout() {
    await onLogout();
    navigate("/", { replace: true });
  }


  function updateAddressField(event) {
    const { name, value, type, checked } = event.target;

    setAddressForm((current) => ({
      ...current,
      [name]: type === "checkbox" ? checked : value,
    }));
  }


  return (
    <main className="account-page">
      <div className="account-container">
        <header className="account-heading">
          <span className="account-eyebrow">YOUR NEXORA</span>
          <h1>My account</h1>
          <p>
            Manage your personal details, orders and saved addresses.
          </p>
        </header>

        <div className="account-layout">
          <aside className="account-sidebar">
            <div className="account-user-summary">
              <div className="account-avatar">
                <UserRound size={24} />
              </div>

              <div>
                <strong>{user?.full_name || "Customer"}</strong>
                <span>{user?.email}</span>
              </div>
            </div>

            <nav
              className="account-navigation"
              aria-label="Account sections"
            >
              <button
                type="button"
                className={activeTab === "profile" ? "active" : ""}
                onClick={() => setActiveTab("profile")}
              >
                <UserRound size={17} />
                Profile
              </button>

              <button
                type="button"
                className={activeTab === "orders" ? "active" : ""}
                onClick={() => setActiveTab("orders")}
              >
                <Package size={17} />
                My orders
              </button>

              <button
                type="button"
                className={activeTab === "addresses" ? "active" : ""}
                onClick={() => setActiveTab("addresses")}
              >
                <MapPin size={17} />
                Addresses
              </button>

              <button
                type="button"
                onClick={handleLogout}
              >
                Sign out
              </button>
            </nav>
          </aside>

          <section className="account-content">
            {message && (
              <p className="account-success" role="status">
                {message}
              </p>
            )}

            {error && (
              <p className="account-error" role="alert">
                {error}
              </p>
            )}

            {loading ? (
              <div className="account-loading">
                Loading your account...
              </div>
            ) : (
              <>
                {activeTab === "profile" && (
                  <section className="account-panel">
                    <div className="account-panel-heading">
                      <h2>Personal information</h2>
                      <p>
                        Keep your contact details up to date.
                      </p>
                    </div>

                    <form
                      className="account-form"
                      onSubmit={saveProfile}
                    >
                      <label htmlFor="account-name">
                        Full name
                      </label>

                      <input
                        id="account-name"
                        value={profile.full_name}
                        onChange={(event) =>
                          setProfile((current) => ({
                            ...current,
                            full_name: event.target.value,
                          }))
                        }
                        minLength={2}
                        maxLength={120}
                        required
                      />

                      <label htmlFor="account-email">
                        Email address
                      </label>

                      <input
                        id="account-email"
                        value={user?.email || ""}
                        disabled
                        readOnly
                      />

                      <label htmlFor="account-phone">
                        Phone number
                      </label>

                      <input
                        id="account-phone"
                        type="tel"
                        autoComplete="tel"
                        value={profile.phone}
                        onChange={(event) =>
                          setProfile((current) => ({
                            ...current,
                            phone: event.target.value,
                          }))
                        }
                        maxLength={20}
                        placeholder="Enter your phone number"
                      />

                      <button
                        className="account-submit-button"
                        type="submit"
                        disabled={saving}
                      >
                        <Save size={16} />
                        {saving ? "Saving..." : "Save changes"}
                      </button>
                    </form>
                  </section>
                )}

                {activeTab === "orders" && (
                  <section className="account-panel">
                    <div className="account-panel-heading">
                      <h2>Order history</h2>
                      <p>
                        View your purchases and delivery progress.
                      </p>
                    </div>

                    {!orders.length ? (
                      <div className="account-empty">
                        <Package size={30} />
                        <h3>No orders yet</h3>
                        <p>
                          Your orders will appear here after your first
                          purchase.
                        </p>

                        <Link to="/collections">
                          Explore collections
                          <ArrowRight size={15} />
                        </Link>
                      </div>
                    ) : (
                      <div className="account-order-list">
                        {orders.map((order) => (
                          <article
                            className="account-order-card"
                            key={order.id}
                          >
                            <div>
                              <span>
                                ORDER {order.order_number || order.id}
                              </span>

                              <h3>
                                {(order.status || "Processing")
                                  .replaceAll("_", " ")}
                              </h3>

                              <p>
                                {order.created_at
                                  ? new Date(
                                      order.created_at
                                    ).toLocaleDateString("en-IN")
                                  : "Date unavailable"}
                              </p>
                            </div>

                            <div className="account-order-right">
                              <strong>
                                {formatCurrency(order.total_amount)}
                              </strong>

                              <Link
                                to={`/account/orders/${order.id}`}
                              >
                                View order
                                <ArrowRight size={14} />
                              </Link>
                            </div>
                          </article>
                        ))}
                      </div>
                    )}
                  </section>
                )}

                {activeTab === "addresses" && (
                  <section className="account-panel">
                    <div className="account-panel-heading account-address-heading">
                      <div>
                        <h2>Saved addresses</h2>
                        <p>
                          Manage your delivery addresses.
                        </p>
                      </div>

                      <button
                        type="button"
                        className="account-secondary-button"
                        onClick={
                          showAddressForm
                            ? cancelAddressForm
                            : startAddingAddress
                        }
                      >
                        {showAddressForm ? (
                          <>
                            <X size={16} />
                            Close
                          </>
                        ) : (
                          <>
                            <Plus size={16} />
                            Add address
                          </>
                        )}
                      </button>
                    </div>

                    {showAddressForm && (
                      <form
                        className="account-form address-form"
                        onSubmit={saveAddress}
                      >
                        <h3>
                          {editingAddressId
                            ? "Edit address"
                            : "Add a new address"}
                        </h3>

                        <label htmlFor="address-name">
                          Recipient name
                        </label>

                        <input
                          id="address-name"
                          name="full_name"
                          required
                          minLength={2}
                          maxLength={120}
                          value={addressForm.full_name}
                          onChange={updateAddressField}
                        />

                        <label htmlFor="address-phone">
                          Phone number
                        </label>

                        <input
                          id="address-phone"
                          name="phone"
                          type="tel"
                          autoComplete="tel"
                          required
                          minLength={10}
                          maxLength={20}
                          value={addressForm.phone}
                          onChange={updateAddressField}
                        />

                        <label htmlFor="address-line-one">
                          Address line 1
                        </label>

                        <input
                          id="address-line-one"
                          name="address_line_1"
                          required
                          minLength={5}
                          maxLength={255}
                          value={addressForm.address_line_1}
                          onChange={updateAddressField}
                        />

                        <label htmlFor="address-line-two">
                          Address line 2
                        </label>

                        <input
                          id="address-line-two"
                          name="address_line_2"
                          maxLength={255}
                          value={addressForm.address_line_2}
                          onChange={updateAddressField}
                        />

                        <label htmlFor="address-landmark">
                          Landmark
                        </label>

                        <input
                          id="address-landmark"
                          name="landmark"
                          maxLength={180}
                          value={addressForm.landmark}
                          onChange={updateAddressField}
                        />

                        <div className="account-form-row">
                          <div>
                            <label htmlFor="address-city">
                              City
                            </label>

                            <input
                              id="address-city"
                              name="city"
                              required
                              minLength={2}
                              maxLength={100}
                              value={addressForm.city}
                              onChange={updateAddressField}
                            />
                          </div>

                          <div>
                            <label htmlFor="address-state">
                              State
                            </label>

                            <input
                              id="address-state"
                              name="state"
                              required
                              minLength={2}
                              maxLength={100}
                              value={addressForm.state}
                              onChange={updateAddressField}
                            />
                          </div>
                        </div>

                        <label htmlFor="address-postal">
                          PIN code
                        </label>

                        <input
                          id="address-postal"
                          name="postal_code"
                          inputMode="numeric"
                          pattern="[0-9]{5,12}"
                          maxLength={12}
                          required
                          value={addressForm.postal_code}
                          onChange={updateAddressField}
                        />

                        <label htmlFor="address-country">
                          Country
                        </label>

                        <input
                          id="address-country"
                          name="country"
                          required
                          minLength={2}
                          maxLength={80}
                          value={addressForm.country}
                          onChange={updateAddressField}
                        />

                        <label className="account-inline-check">
                          <input
                            type="checkbox"
                            name="is_default"
                            checked={addressForm.is_default}
                            onChange={updateAddressField}
                          />
                          Set as default address
                        </label>

                        <button
                          className="account-submit-button"
                          type="submit"
                          disabled={saving}
                        >
                          {saving
                            ? "Saving address..."
                            : editingAddressId
                              ? "Update address"
                              : "Save address"}
                        </button>
                      </form>
                    )}

                    {!addresses.length ? (
                      <div className="account-empty">
                        <MapPin size={30} />
                        <h3>No saved addresses</h3>
                        <p>
                          Add an address to make future checkout faster.
                        </p>
                      </div>
                    ) : (
                      <div className="account-address-list">
                        {addresses.map((address) => (
                          <article
                            className="account-address-card"
                            key={address.id}
                          >
                            <div>
                              <strong>{address.full_name}</strong>

                              {address.is_default && (
                                <span className="default-address-label">
                                  Default
                                </span>
                              )}

                              <p>{address.address_line_1}</p>

                              {address.address_line_2 && (
                                <p>{address.address_line_2}</p>
                              )}

                              {address.landmark && (
                                <p>Near {address.landmark}</p>
                              )}

                              <p>
                                {address.city}, {address.state}{" "}
                                {address.postal_code}
                              </p>

                              <p>{address.country}</p>
                              <p>{address.phone}</p>
                            </div>

                            <div className="account-address-actions">
                              <button
                                type="button"
                                className="account-delete-button"
                                onClick={() =>
                                  startEditingAddress(address)
                                }
                                aria-label="Edit address"
                                title="Edit address"
                              >
                                <Pencil size={15} />
                              </button>

                              <button
                                type="button"
                                className="account-delete-button"
                                onClick={() =>
                                  removeAddress(address.id)
                                }
                                aria-label="Delete address"
                                title="Delete address"
                              >
                                <Trash2 size={16} />
                              </button>
                            </div>
                          </article>
                        ))}
                      </div>
                    )}
                  </section>
                )}
              </>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}
