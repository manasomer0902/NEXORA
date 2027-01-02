
import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useState,
} from "react";

import {
  Routes,
  Route,
  useLocation,
} from "react-router-dom";

import {
  AnimatePresence,
  motion,
  useReducedMotion,
} from "motion/react";

import {
  ArrowRight,
  ArrowUpRight,
  ChevronDown,
  Heart,
  Menu,
  Search,
  ShoppingBag,
  UserRound,
  X,
  Sparkles,
  Mail,
  KeyRound,
} from "lucide-react";

import SocialLinks from "./components/common/SocialLinks";
import ProtectedRoute from "./components/common/ProtectedRoute";

import { useShopping } from "./hooks/useShopping";

import { getCatalogueCategories } from "./services/catalogue";

import {
  getStorefrontHome,
  subscribeToNewsletter,
} from "./services/storefront";

import {
  getCurrentCustomer,
  logoutCustomer,
} from "./services/account";

import { siteConfig } from "./config/siteConfig";

import "./App.css";

// ============================================================
// LAZY-LOADED PAGES
// ============================================================

const CataloguePage = lazy(() => import("./pages/CataloguePage"));
const ProductPage = lazy(() => import("./pages/ProductPage"));
const CartPage = lazy(() => import("./pages/CartPage"));
const WishlistPage = lazy(() => import("./pages/WishlistPage"));

const LoginPage = lazy(() => import("./pages/LoginPage"));
const RegisterPage = lazy(() => import("./pages/RegisterPage"));
const AccountPage = lazy(() => import("./pages/AccountPage"));
const OrderDetailsPage = lazy(() => import("./pages/OrderDetailsPage"));

const CheckoutPage = lazy(() => import("./pages/CheckoutPage"));

// Admin dashboard session and protected routes
const AdminSession = lazy(
  () => import("./components/admin/AdminSession")
);

// Shared animation variants
const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  visible: { opacity: 1, y: 0 },
};

// ============================================================
// SHARED BRAND IDENTITY
// ============================================================

function BrandMark() {
  return (
    <a
      className="brand"
      href="/"
      aria-label={`${siteConfig.brand.name} home`}
    >
      <img
        src={siteConfig.brand.logo}
        alt=""
        className="brand-icon"
      />

      <span>
        {siteConfig.brand.name}
        <span className="brand-dot">.</span>
      </span>
    </a>
  );
}

// ============================================================
// ANNOUNCEMENT BAR
// ============================================================

function AnnouncementBar({ announcement }) {
  if (!announcement?.message || announcement?.is_active === false) {
    return null;
  }

  return (
    <div className="announcement-bar">
      <p>{announcement.message}</p>

      {announcement.link_url && (
        <a href={announcement.link_url}>
          {announcement.link_label || "Discover more"}
          <ArrowUpRight size={13} />
        </a>
      )}
    </div>
  );
}

// ============================================================
// MAIN NAVIGATION
// ============================================================

function Header({ categories = [] }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [activeCategory, setActiveCategory] = useState(null);

  const { cartCount } = useShopping();

  useEffect(() => {
    document.body.classList.toggle("menu-open", mobileOpen);

    return () => document.body.classList.remove("menu-open");
  }, [mobileOpen]);

  function closeMenus() {
    setMobileOpen(false);
    setActiveCategory(null);
  }

  return (
    <header className="site-header">
      <div className="header-main container">
        <button
          className="icon-button mobile-menu-button"
          aria-label={mobileOpen ? "Close navigation" : "Open navigation"}
          onClick={() => setMobileOpen((value) => !value)}
        >
          {mobileOpen ? <X /> : <Menu />}
        </button>

        <BrandMark />

        <form
          className={`header-search ${searchOpen ? "search-expanded" : ""}`}
          onSubmit={(event) => {
            event.preventDefault();

            if (searchTerm.trim()) {
              window.location.href =
                `/search?q=${encodeURIComponent(searchTerm.trim())}`;
            }
          }}
        >
          <Search size={17} />

          <input
            aria-label="Search products"
            placeholder="Search for products, brands and more"
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
          />

          <button type="submit" className="search-submit">
            Search
          </button>
        </form>

        <div className="header-actions">
          <button
            className="icon-button mobile-search-button"
            aria-label="Open search"
            onClick={() => setSearchOpen((value) => !value)}
          >
            <Search />
          </button>

          <a
            className="icon-button desktop-action"
            href="/account"
            aria-label="Account"
          >
            <UserRound />
          </a>

          <a
            className="icon-button desktop-action"
            href="/wishlist"
            aria-label="Wishlist"
          >
            <Heart />
          </a>

          <a
            className="icon-button cart-action"
            href="/cart"
            aria-label="Shopping bag"
          >
            <ShoppingBag />
            <span className="cart-count">{cartCount}</span>
          </a>
        </div>
      </div>

      <AnimatePresence>
        {searchOpen && (
          <motion.form
            className="mobile-search-panel"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            onSubmit={(event) => {
              event.preventDefault();

              if (searchTerm.trim()) {
                window.location.href =
                  `/search?q=${encodeURIComponent(searchTerm.trim())}`;
              }
            }}
          >
            <input
              autoFocus
              placeholder="What are you looking for?"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
            />

            <button type="submit" aria-label="Search">
              <ArrowRight size={18} />
            </button>
          </motion.form>
        )}
      </AnimatePresence>

      <nav className={`category-nav ${mobileOpen ? "nav-open" : ""}`}>
        <div className="category-nav-inner container">
          <a href="/" onClick={closeMenus}>
            Home
          </a>

          {categories
            .filter((category) => !category.parent_id)
            .map((category) => {
              const children = categories.filter(
                (item) => item.parent_id === category.id
              );

              return (
                <div
                  className="nav-category"
                  key={category.id}
                  onMouseEnter={() => setActiveCategory(category.id)}
                  onMouseLeave={() => setActiveCategory(null)}
                >
                  <button
                    className="nav-category-trigger"
                    onClick={() =>
                      setActiveCategory((current) =>
                        current === category.id ? null : category.id
                      )
                    }
                    aria-expanded={activeCategory === category.id}
                  >
                    {category.name}

                    {children.length > 0 && (
                      <ChevronDown size={14} />
                    )}
                  </button>

                  <AnimatePresence>
                    {children.length > 0 &&
                      activeCategory === category.id && (
                        <motion.div
                          className="category-dropdown"
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          exit={{ opacity: 0, y: 8 }}
                          transition={{ duration: 0.18 }}
                        >
                          {children.map((child) => (
                            <a
                              key={child.id}
                              href={`/category/${child.slug}`}
                              onClick={closeMenus}
                            >
                              {child.name}
                              <ArrowUpRight size={14} />
                            </a>
                          ))}
                        </motion.div>
                      )}
                  </AnimatePresence>
                </div>
              );
            })}
        </div>
      </nav>

      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            className="mobile-nav-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={closeMenus}
          />
        )}
      </AnimatePresence>
    </header>
  );
}

// ============================================================
// HOMEPAGE HERO
// ============================================================

function HeroSection({ banners = [] }) {
  const activeBanners = banners.filter(
    (banner) => banner.is_active !== false
  );

  const banner = activeBanners[0];

  return (
    <section className="hero-section">
      {banner?.image_url && (
        <div className="hero-image-wrap">
          <img
            className="hero-background-image"
            src={banner.image_url}
            alt={banner.image_alt || banner.title || "NEXORA collection"}
          />
        </div>
      )}

      <div className="hero-overlay" />

      <div className="hero-content container">
        <motion.div
          initial="hidden"
          animate="visible"
          variants={{
            visible: {
              transition: { staggerChildren: 0.12 },
            },
          }}
        >
          <motion.div variants={fadeUp} className="hero-eyebrow">
            <Sparkles size={14} />
            <span>{banner?.eyebrow || "THE NEXORA EXPERIENCE"}</span>
          </motion.div>

          <motion.h1 variants={fadeUp}>
            {banner?.title || "Beyond Shopping."}
            <span>{banner?.subtitle || "Into Living."}</span>
          </motion.h1>

          <motion.p variants={fadeUp}>
            {banner?.description ||
              "Discover a more considered way to shop. Explore technology, fashion and everyday essentials in one place."}
          </motion.p>

          <motion.div variants={fadeUp} className="hero-actions">
            <a
              className="button button-primary"
              href={banner?.link_url || "/collections"}
            >
              {banner?.link_label || "Explore Collection"}
              <ArrowUpRight size={17} />
            </a>

            <a className="hero-text-link" href="/about">
              Discover NEXORA <ArrowRight size={16} />
            </a>
          </motion.div>
        </motion.div>

        <div className="hero-bottom-note">
          <span>CURATED FOR EVERYDAY LIVING</span>
          <span>01 / 01</span>
        </div>
      </div>
    </section>
  );
}

// ============================================================
// REUSABLE SECTION HEADING
// ============================================================

function SectionHeading({
  eyebrow,
  title,
  description,
  link,
  linkLabel,
}) {
  return (
    <div className="section-heading">
      <div>
        {eyebrow && (
          <span className="section-eyebrow">{eyebrow}</span>
        )}

        <h2>{title}</h2>

        {description && <p>{description}</p>}
      </div>

      {link && (
        <a className="section-link" href={link}>
          {linkLabel || "View all"}
          <ArrowUpRight size={16} />
        </a>
      )}
    </div>
  );
}

// ============================================================
// HOMEPAGE CATEGORIES
// ============================================================

function CategorySection({ categories = [] }) {
  const visibleCategories = categories.filter(
    (category) =>
      category.is_active !== false &&
      !category.parent_id
  );

  if (!visibleCategories.length) return null;

  return (
    <section className="content-section category-section container">
      <SectionHeading
        eyebrow="FIND YOUR STYLE"
        title="Explore Categories"
        description="Thoughtfully selected essentials across the things you love."
      />

      <div className="category-grid">
        {visibleCategories.map((category, index) => (
          <motion.a
            className="category-card"
            href={`/category/${category.slug}`}
            key={category.id}
            initial={{ opacity: 0, y: 22 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.15 }}
            transition={{ duration: 0.45, delay: index * 0.06 }}
          >
            <div className="category-image-wrap">
              {category.image_url ? (
                <img
                  src={category.image_url}
                  alt={category.name}
                  loading="lazy"
                />
              ) : (
                <div className="category-image-placeholder">
                  <Sparkles size={28} />
                </div>
              )}

              <span className="category-card-arrow">
                <ArrowUpRight size={19} />
              </span>
            </div>

            <div className="category-card-info">
              <h3>{category.name}</h3>

              {category.description && (
                <p>{category.description}</p>
              )}
            </div>
          </motion.a>
        ))}
      </div>
    </section>
  );
}

// ============================================================
// REUSABLE PRODUCT CARD
// ============================================================

function ProductCard({ product }) {
  const image =
    product.primary_image_url ||
    product.image_url ||
    product.images?.[0]?.image_url;

  return (
    <motion.article
      className="product-card"
      whileHover={{ y: -5 }}
      transition={{ duration: 0.22 }}
    >
      <a
        href={`/product/${product.slug}`}
        className="product-image-wrap"
      >
        {image ? (
          <img src={image} alt={product.name} loading="lazy" />
        ) : (
          <div className="product-image-placeholder">
            <ShoppingBag size={30} />
          </div>
        )}

        {product.badge && (
          <span className="product-badge">{product.badge}</span>
        )}

        <span className="product-image-action">
          <ArrowUpRight size={18} />
        </span>
      </a>

      <div className="product-card-info">
        {product.category_name && (
          <span className="product-category">
            {product.category_name}
          </span>
        )}

        <a href={`/product/${product.slug}`}>
          <h3>{product.name}</h3>
        </a>

        <div className="product-price">
          <strong>
            {new Intl.NumberFormat("en-IN", {
              style: "currency",
              currency: "INR",
              maximumFractionDigits: 0,
            }).format(Number(product.price || 0))}
          </strong>

          {product.compare_at_price > product.price && (
            <del>
              {new Intl.NumberFormat("en-IN", {
                style: "currency",
                currency: "INR",
                maximumFractionDigits: 0,
              }).format(Number(product.compare_at_price))}
            </del>
          )}
        </div>
      </div>
    </motion.article>
  );
}

// ============================================================
// HOMEPAGE PRODUCT SECTIONS
// ============================================================

function ProductSection({ section }) {
  const products = section.products || [];

  if (!section.is_active || products.length === 0) return null;

  return (
    <section className="content-section product-section container">
      <SectionHeading
        eyebrow={section.eyebrow}
        title={section.title}
        description={section.description}
        link={section.link_url}
        linkLabel={section.link_label}
      />

      <div className="product-grid">
        {products.map((product) => (
          <ProductCard key={product.id} product={product} />
        ))}
      </div>
    </section>
  );
}

// ============================================================
// HOMEPAGE PROMOTION
// ============================================================

function PromotionSection({ promotion }) {
  if (!promotion?.image_url || promotion.is_active === false) {
    return null;
  }

  return (
    <section className="promotion-section container">
      <div className="promotion-image">
        <img
          src={promotion.image_url}
          alt={promotion.image_alt || promotion.title}
        />

        <div className="promotion-content">
          {promotion.eyebrow && (
            <span className="section-eyebrow">
              {promotion.eyebrow}
            </span>
          )}

          <h2>{promotion.title}</h2>

          {promotion.description && (
            <p>{promotion.description}</p>
          )}

          {promotion.link_url && (
            <a
              className="button button-primary"
              href={promotion.link_url}
            >
              {promotion.link_label || "Discover more"}
              <ArrowUpRight size={17} />
            </a>
          )}
        </div>
      </div>
    </section>
  );
}

// ============================================================
// CUSTOMER TESTIMONIALS
// ============================================================

function TestimonialsSection({ testimonials = [] }) {
  const visible = testimonials.filter(
    (item) => item.is_active !== false
  );

  if (!visible.length) return null;

  return (
    <section className="content-section testimonials-section">
      <div className="container">
        <SectionHeading
          eyebrow="CUSTOMER STORIES"
          title="Experiences that matter."
          description="What customers are saying about their NEXORA experience."
        />

        <div className="testimonial-grid">
          {visible.map((item) => (
            <article className="testimonial-card" key={item.id}>
              <div
                className="testimonial-stars"
                aria-label={`${item.rating || 5} out of 5 stars`}
              >
                {"★".repeat(
                  Math.max(0, Math.min(5, item.rating || 5))
                )}
              </div>

              <blockquote>
                {item.message || item.review}
              </blockquote>

              <div className="testimonial-author">
                <strong>{item.customer_name}</strong>

                {item.subtitle && <span>{item.subtitle}</span>}
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

// ============================================================
// NEWSLETTER SUBSCRIPTION
// ============================================================

function NewsletterSection() {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState("idle");

  async function handleSubmit(event) {
    event.preventDefault();

    if (!email.trim()) return;

    setStatus("loading");

    try {
      await subscribeToNewsletter(email.trim());
      setStatus("success");
      setEmail("");
    } catch {
      setStatus("error");
    }
  }

  return (
    <section className="newsletter-section">
      <div className="container newsletter-inner">
        <div className="newsletter-copy">
          <span className="section-eyebrow">
            THE NEXORA LETTER
          </span>

          <h2>A little more inspiration.</h2>

          <p>
            Be the first to hear about new collections and updates.
          </p>
        </div>

        <form
          className="newsletter-form"
          onSubmit={handleSubmit}
        >
          <div className="newsletter-input-wrap">
            <Mail size={18} />

            <input
              type="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="Enter your email address"
              aria-label="Email address"
            />

            <button
              type="submit"
              disabled={status === "loading"}
            >
              {status === "loading" ? "Joining..." : "Subscribe"}
              <ArrowUpRight size={16} />
            </button>
          </div>

          {status === "success" && (
            <p className="form-message success-message">
              Thank you for subscribing.
            </p>
          )}

          {status === "error" && (
            <p className="form-message error-message">
              We couldn't complete your subscription. Please try again.
            </p>
          )}
        </form>
      </div>
    </section>
  );
}

// ============================================================
// FOOTER
// ============================================================

function Footer() {
  return (
    <footer className="site-footer">
      <div className="container footer-main">
        <div className="footer-brand-column">
          <BrandMark />

          <p>
            A considered destination for technology, fashion and modern living.
          </p>

          <SocialLinks className="footer-socials" />
        </div>

        <div className="footer-link-column">
          <h3>Explore</h3>
          <a href="/collections">Collections</a>
          <a href="/new-arrivals">New arrivals</a>
          <a href="/about">About NEXORA</a>
        </div>

        <div className="footer-link-column">
          <h3>Customer care</h3>
          <a href="/contact">Contact us</a>
          <a href="/shipping-policy">Shipping information</a>
          <a href="/returns-policy">Returns & refunds</a>
        </div>

        <div className="footer-link-column">
          <h3>Information</h3>
          <a href="/privacy-policy">Privacy policy</a>
          <a href="/terms">Terms & conditions</a>
          <a href="/faq">FAQs</a>
        </div>
      </div>

      <div className="container footer-bottom">
        <span>
          © {new Date().getFullYear()} NEXORA. All rights reserved.
        </span>

        <span className="footer-bottom-right">
          <span>Designed for everyday living.</span>

          <a
            href="/admin/login"
            className="footer-admin-access"
            aria-label="Administrator access"
            title="Administrator access"
          >
            <KeyRound size={13} strokeWidth={1.7} />
          </a>
        </span>
      </div>
    </footer>
  );
}

// ============================================================
// STOREFRONT LOADING SKELETON
// ============================================================

function StorefrontLoading() {
  return (
    <div
      className="storefront-loading container"
      aria-label="Loading storefront"
    >
      <div className="loading-line loading-wide" />
      <div className="loading-line" />

      <div className="loading-cards">
        <div />
        <div />
        <div />
        <div />
      </div>
    </div>
  );
}

// ============================================================
// HOMEPAGE
// ============================================================

function HomePage() {
  const [home, setHome] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);

  useEffect(() => {
    let mounted = true;

    getStorefrontHome()
      .then((data) => {
        if (mounted) {
          setHome(data);
          setLoadError(false);
        }
      })
      .catch(() => {
        if (mounted) setLoadError(true);
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    return () => {
      mounted = false;
    };
  }, []);

  if (loading) {
    return (
      <>
        <Header />
        <StorefrontLoading />
        <Footer />
      </>
    );
  }

  const data = home || {};

  const sections = (data.sections || []).filter(
    (section) => section.is_active !== false
  );

  return (
    <>
      <AnnouncementBar announcement={data.announcement} />

      <Header categories={data.categories || []} />

      <main>
        <HeroSection banners={data.hero_banners || []} />

        {loadError && (
          <div className="api-notice container">
            Store content is temporarily unavailable. The storefront will
            display live content once the service is available.
          </div>
        )}

        <CategorySection categories={data.categories || []} />

        {sections.map((section) => (
          <ProductSection key={section.id} section={section} />
        ))}

        <PromotionSection promotion={data.promotion} />

        <TestimonialsSection
          testimonials={data.testimonials || []}
        />

        <NewsletterSection />
      </main>

      <Footer />
    </>
  );
}

// ============================================================
// CATALOGUE LAYOUT
// ============================================================

function CatalogueLayout() {
  const [categories, setCategories] = useState([]);

  useEffect(() => {
    let active = true;

    async function loadCategories() {
      try {
        const data = await getCatalogueCategories();

        if (!active) return;

        const items = Array.isArray(data)
          ? data
          : data?.items || data?.categories || [];

        setCategories(Array.isArray(items) ? items : []);
      } catch {
        if (active) setCategories([]);
      }
    }

    loadCategories();

    return () => {
      active = false;
    };
  }, []);

  return (
    <>
      <Header categories={categories} />
      <CataloguePage />
      <Footer />
    </>
  );
}

// ============================================================
// PRODUCT LAYOUT
// ============================================================

function CatalogueLayoutWithProduct() {
  return (
    <>
      <Header />
      <ProductPage />
      <Footer />
    </>
  );
}

// ============================================================
// CART LAYOUT
// ============================================================

function CatalogueLayoutWithCart() {
  return (
    <>
      <Header />
      <CartPage />
      <Footer />
    </>
  );
}

// ============================================================
// WISHLIST LAYOUT
// ============================================================

function CatalogueLayoutWithWishlist() {
  return (
    <>
      <Header />
      <WishlistPage />
      <Footer />
    </>
  );
}

// ============================================================
// CUSTOMER AUTHENTICATION SESSION
// ============================================================

function AccountSession() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const location = useLocation();
  const path = location.pathname;

  const {
    syncAuthenticatedShopping,
    resetShoppingSession,
  } = useShopping();


  const refreshUser = useCallback(async () => {
    try {
      const data = await getCurrentCustomer();
      const currentUser = data?.user || data;

      if (!currentUser?.id) {
        throw new Error("Authentication could not be verified.");
      }

      setUser(currentUser);

      await syncAuthenticatedShopping();

      return currentUser;
    } catch (error) {
      setUser(null);
      resetShoppingSession();
      throw error;
    } finally {
      setLoading(false);
    }
  }, [syncAuthenticatedShopping, resetShoppingSession]);


  useEffect(() => {
    if (path === "/login" || path === "/register") {
      return;
    }

    let active = true;

    async function loadSession() {
      try {
        const data = await getCurrentCustomer();
        const currentUser = data?.user || data;

        if (!currentUser?.id) {
          throw new Error("No authenticated customer.");
        }

        if (active) {
          setUser(currentUser);
        }

        await syncAuthenticatedShopping();
      } catch {
        if (active) {
          setUser(null);
          resetShoppingSession();
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadSession();

    return () => {
      active = false;
    };
  }, [
    path,
    syncAuthenticatedShopping,
    resetShoppingSession,
  ]);


  async function handleLogout() {
    try {
      await logoutCustomer();
    } finally {
      setUser(null);
      resetShoppingSession();
    }
  }


  if (path === "/register") {
    return (
      <>
        <Header />
        <RegisterPage onLogin={refreshUser} />
        <Footer />
      </>
    );
  }


  if (path === "/login") {
    return (
      <>
        <Header />
        <LoginPage onLogin={refreshUser} />
        <Footer />
      </>
    );
  }


  if (path === "/account") {
    return (
      <ProtectedRoute user={user} loading={loading}>
        <Header />
        <AccountPage
          user={user}
          onLogout={handleLogout}
          onRefresh={refreshUser}
        />
        <Footer />
      </ProtectedRoute>
    );
  }


  if (path === "/account/checkout") {
    return (
      <ProtectedRoute user={user} loading={loading}>
        <Header />
        <CheckoutPage />
        <Footer />
      </ProtectedRoute>
    );
  }


  if (path.startsWith("/account/orders/")) {
    return (
      <ProtectedRoute user={user} loading={loading}>
        <Header />
        <OrderDetailsPage />
        <Footer />
      </ProtectedRoute>
    );
  }


  return <HomePage />;
}
// ============================================================
// GLOBAL ROUTE LOADING FALLBACK
// ============================================================

function RouteLoading() {
  return (
    <div
      role="status"
      aria-live="polite"
      style={{
        minHeight: "60vh",
        display: "grid",
        placeItems: "center",
        color: "var(--color-text-secondary)",
        background: "var(--color-bg)",
      }}
    >
      Loading NEXORA...
    </div>
  );
}

// ============================================================
// MAIN APPLICATION ROUTER
// ============================================================

export default function App() {
  const shouldReduceMotion = useReducedMotion();

  return (
    <motion.div
      className="app-shell"
      initial={shouldReduceMotion ? false : { opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.35 }}
    >
      <Suspense fallback={<RouteLoading />}>
        <Routes>
          {/* Homepage */}
          <Route
            path="/"
            element={<HomePage />}
          />

          {/* Product catalogue */}
          <Route
            path="/collections"
            element={<CatalogueLayout />}
          />

          <Route
            path="/category/:slug"
            element={<CatalogueLayout />}
          />

          <Route
            path="/search"
            element={<CatalogueLayout />}
          />

          {/* Product details */}
          <Route
            path="/product/:slug"
            element={<CatalogueLayoutWithProduct />}
          />

          {/* Shopping cart */}
          <Route
            path="/cart"
            element={<CatalogueLayoutWithCart />}
          />

          {/* Customer wishlist */}
          <Route
            path="/wishlist"
            element={<CatalogueLayoutWithWishlist />}
          />

          {/* Customer login */}
          <Route
            path="/login"
            element={<AccountSession />}
          />

          {/* Customer registration */}
          <Route
            path="/register"
            element={<AccountSession />}
          />

          {/* Customer account and checkout */}
          <Route
            path="/account/*"
            element={<AccountSession />}
          />

          {/* Protected administrator dashboard */}
          <Route
            path="/admin/*"
            element={<AdminSession />}
          />

          {/* Unknown routes return to the homepage */}
          <Route
            path="*"
            element={<HomePage />}
          />
        </Routes>
      </Suspense>
    </motion.div>
  );
}
