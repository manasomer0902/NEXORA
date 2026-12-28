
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
} from "lucide-react";
import {
  createCustomerAddress,
  deleteCustomerAddress,
  getCustomerAddresses,
  getCustomerOrders,
  updateCustomerProfile,
} from "../services/account";
import "./AccountPages.css";

const EMPTY_ADDRESS = {
  full_name: "",
  phone: "",
  address_line_1: "",
  address_line_2: "",
  city: "",
  state: "",
  postal_code: "",
  country: "India",
  address_type: "home",
  is_default: false,
};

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
  const [showAddressForm, setShowAddressForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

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
          : addressResponse?.items || addressResponse?.addresses || [];

        const orderItems = Array.isArray(orderResponse)
          ? orderResponse
          : orderResponse?.items || orderResponse?.orders || [];

        setAddresses(addressItems);
        setOrders(orderItems);
      } catch {
        if (active) {
          setError("We couldn't load all your account information.");
        }
      } finally {
        if (active) setLoading(false);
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
      await updateCustomerProfile(profile);
      await onRefresh();
      setMessage("Your profile has been updated.");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to update your profile."
      );
    } finally {
      setSaving(false);
    }
  }

  async function saveAddress(event) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");

    try {
      await createCustomerAddress(addressForm);

      const response = await getCustomerAddresses();
      const items = Array.isArray(response)
        ? response
        : response?.items || response?.addresses || [];

      setAddresses(items);
      setAddressForm(EMPTY_ADDRESS);
      setShowAddressForm(false);
      setMessage("Your address has been saved.");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to save this address."
      );
    } finally {
      setSaving(false);
    }
  }

  async function removeAddress(addressId) {
    setError("");
    setMessage("");

    try {
      await deleteCustomerAddress(addressId);
      setAddresses((current) =>
        current.filter((address) => address.id !== addressId)
      );
      setMessage("Address removed.");
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to remove this address."
      );
    }
  }

  async function handleLogout() {
    await onLogout();
    navigate("/", { replace: true });
  }

  return (
    <main className="account-page">
      <div className="account-container">
        <header className="account-heading">
          <span className="account-eyebrow">YOUR NEXORA</span>
          <h1>My account</h1>
          <p>Manage your personal details, orders and saved addresses.</p>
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

            <nav className="account-navigation" aria-label="Account sections">
              <button
                className={activeTab === "profile" ? "active" : ""}
                onClick={() => setActiveTab("profile")}
              >
                <UserRound size={17} /> Profile
              </button>

              <button
                className={activeTab === "orders" ? "active" : ""}
                onClick={() => setActiveTab("orders")}
              >
                <Package size={17} /> My orders
              </button>

              <button
                className={activeTab === "addresses" ? "active" : ""}
                onClick={() => setActiveTab("addresses")}
              >
                <MapPin size={17} /> Addresses
              </button>

              <button onClick={handleLogout}>
                Sign out
              </button>
            </nav>
          </aside>

          <section className="account-content">
            {message && (
              <p className="account-success" role="status">{message}</p>
            )}

            {error && (
              <p className="account-error" role="alert">{error}</p>
            )}

            {loading ? (
              <div className="account-loading">Loading your account...</div>
            ) : (
              <>
                {activeTab === "profile" && (
                  <section className="account-panel">
                    <div className="account-panel-heading">
                      <h2>Personal information</h2>
                      <p>Keep your contact details up to date.</p>
                    </div>

                    <form className="account-form" onSubmit={saveProfile}>
                      <label htmlFor="account-name">Full name</label>
                      <input
                        id="account-name"
                        value={profile.full_name}
                        onChange={(event) =>
                          setProfile((current) => ({
                            ...current,
                            full_name: event.target.value,
                          }))
                        }
                        required
                      />

                      <label htmlFor="account-email">Email address</label>
                      <input
                        id="account-email"
                        value={user?.email || ""}
                        disabled
                        readOnly
                      />

                      <label htmlFor="account-phone">Phone number</label>
                      <input
                        id="account-phone"
                        value={profile.phone}
                        onChange={(event) =>
                          setProfile((current) => ({
                            ...current,
                            phone: event.target.value,
                          }))
                        }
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
                      <p>View your purchases and delivery progress.</p>
                    </div>

                    {!orders.length ? (
                      <div className="account-empty">
                        <Package size={30} />
                        <h3>No orders yet</h3>
                        <p>Your orders will appear here after your first purchase.</p>
                        <Link to="/collections">
                          Explore collections <ArrowRight size={15} />
                        </Link>
                      </div>
                    ) : (
                      <div className="account-order-list">
                        {orders.map((order) => (
                          <article className="account-order-card" key={order.id}>
                            <div>
                              <span>ORDER {order.order_number || order.id}</span>
                              <h3>{order.status?.replaceAll("_", " ") || "Processing"}</h3>
                              <p>
                                {order.created_at
                                  ? new Date(order.created_at).toLocaleDateString("en-IN")
                                  : "Date unavailable"}
                              </p>
                            </div>

                            <div className="account-order-right">
                              <strong>
                                {new Intl.NumberFormat("en-IN", {
                                  style: "currency",
                                  currency: "INR",
                                  maximumFractionDigits: 0,
                                }).format(Number(order.total_amount || 0))}
                              </strong>
                              <Link to={`/account/orders/${order.id}`}>
                                View order <ArrowRight size={14} />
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
                        <p>Manage your delivery addresses.</p>
                      </div>

                      <button
                        className="account-secondary-button"
                        onClick={() => setShowAddressForm((value) => !value)}
                      >
                        <Plus size={16} /> Add address
                      </button>
                    </div>

                    {showAddressForm && (
                      <form className="account-form address-form" onSubmit={saveAddress}>
                        <label htmlFor="address-name">Recipient name</label>
                        <input
                          id="address-name"
                          required
                          value={addressForm.full_name}
                          onChange={(event) =>
                            setAddressForm((current) => ({
                              ...current,
                              full_name: event.target.value,
                            }))
                          }
                        />

                        <label htmlFor="address-phone">Phone number</label>
                        <input
                          id="address-phone"
                          required
                          value={addressForm.phone}
                          onChange={(event) =>
                            setAddressForm((current) => ({
                              ...current,
                              phone: event.target.value,
                            }))
                          }
                        />

                        <label htmlFor="address-line-one">Address line 1</label>
                        <input
                          id="address-line-one"
                          required
                          value={addressForm.address_line_1}
                          onChange={(event) =>
                            setAddressForm((current) => ({
                              ...current,
                              address_line_1: event.target.value,
                            }))
                          }
                        />

                        <label htmlFor="address-line-two">Address line 2</label>
                        <input
                          id="address-line-two"
                          value={addressForm.address_line_2}
                          onChange={(event) =>
                            setAddressForm((current) => ({
                              ...current,
                              address_line_2: event.target.value,
                            }))
                          }
                        />

                        <div className="account-form-row">
                          <div>
                            <label htmlFor="address-city">City</label>
                            <input
                              id="address-city"
                              required
                              value={addressForm.city}
                              onChange={(event) =>
                                setAddressForm((current) => ({
                                  ...current,
                                  city: event.target.value,
                                }))
                              }
                            />
                          </div>

                          <div>
                            <label htmlFor="address-state">State</label>
                            <input
                              id="address-state"
                              required
                              value={addressForm.state}
                              onChange={(event) =>
                                setAddressForm((current) => ({
                                  ...current,
                                  state: event.target.value,
                                }))
                              }
                            />
                          </div>
                        </div>

                        <label htmlFor="address-postal">PIN code</label>
                        <input
                          id="address-postal"
                          inputMode="numeric"
                          pattern="[0-9]{6}"
                          maxLength={6}
                          required
                          value={addressForm.postal_code}
                          onChange={(event) =>
                            setAddressForm((current) => ({
                              ...current,
                              postal_code: event.target.value,
                            }))
                          }
                        />

                        <label htmlFor="address-type">Address type</label>
                        <select
                          id="address-type"
                          value={addressForm.address_type}
                          onChange={(event) =>
                            setAddressForm((current) => ({
                              ...current,
                              address_type: event.target.value,
                            }))
                          }
                        >
                          <option value="home">Home</option>
                          <option value="work">Work</option>
                          <option value="other">Other</option>
                        </select>

                        <label className="account-inline-check">
                          <input
                            type="checkbox"
                            checked={addressForm.is_default}
                            onChange={(event) =>
                              setAddressForm((current) => ({
                                ...current,
                                is_default: event.target.checked,
                              }))
                            }
                          />
                          Set as default address
                        </label>

                        <button
                          className="account-submit-button"
                          type="submit"
                          disabled={saving}
                        >
                          {saving ? "Saving address..." : "Save address"}
                        </button>
                      </form>
                    )}

                    {!addresses.length ? (
                      <div className="account-empty">
                        <MapPin size={30} />
                        <h3>No saved addresses</h3>
                        <p>Add an address to make future checkout faster.</p>
                      </div>
                    ) : (
                      <div className="account-address-list">
                        {addresses.map((address) => (
                          <article className="account-address-card" key={address.id}>
                            <div>
                              <strong>{address.full_name}</strong>
                              {address.is_default && <span className="default-address-label">Default</span>}
                              <p>{address.address_line_1}</p>
                              {address.address_line_2 && <p>{address.address_line_2}</p>}
                              <p>
                                {address.city}, {address.state} {address.postal_code}
                              </p>
                              <p>{address.country || "India"}</p>
                              <p>{address.phone}</p>
                            </div>

                            <button
                              type="button"
                              className="account-delete-button"
                              onClick={() => removeAddress(address.id)}
                              aria-label="Delete address"
                            >
                              <Trash2 size={16} />
                            </button>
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
