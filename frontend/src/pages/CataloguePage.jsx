
import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams, useParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  Filter,
  Search,
  SlidersHorizontal,
  X,
} from "lucide-react";
import {
  getCatalogueCategories,
  getCatalogueProducts,
} from "../services/catalogue";
import "./CataloguePage.css";

const PAGE_SIZE = 12;

const SORT_OPTIONS = [
  { value: "newest", label: "Newest arrivals" },
  { value: "price_asc", label: "Price: Low to High" },
  { value: "price_desc", label: "Price: High to Low" },
  { value: "popular", label: "Popularity" },
];

function formatPrice(value) {
  if (value === null || value === undefined || value === "") {
    return "Price unavailable";
  }

  const amount = Number(value);

  if (!Number.isFinite(amount)) {
    return "Price unavailable";
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

function ProductCard({ product }) {
  const image =
    product.primary_image_url ||
    product.image_url ||
    product.images?.[0]?.image_url;

  const price = Number(product.price);
  const comparePrice = Number(product.compare_at_price);

  const available =
    product.is_available !== false &&
    product.stock_quantity !== 0;

  return (
    <article className="catalog-product-card">
      <Link
        to={`/product/${product.slug}`}
        className="catalogue-product-image"
        aria-label={`View ${product.name}`}
      >
        {image ? (
          <img src={image} alt={product.name} loading="lazy" />
        ) : (
          <div className="catalogue-image-placeholder">
            Product image unavailable
          </div>
        )}

        {product.badge && (
          <span className="catalogue-product-badge">
            {product.badge}
          </span>
        )}

        {!available && (
          <span className="catalog-stock-badge">
            Out of stock
          </span>
        )}

        <span className="catalogue-image-arrow">
          <ArrowUpRight size={18} />
        </span>
      </Link>

      <div className="catalogue-product-details">
        {product.category_name && (
          <span className="catalogue-product-category">
            {product.category_name}
          </span>
        )}

        <Link to={`/product/${product.slug}`}>
          <h3>{product.name}</h3>
        </Link>

        <div className="catalogue-product-prices">
          <strong>{formatPrice(product.price)}</strong>

          {Number.isFinite(comparePrice) &&
            Number.isFinite(price) &&
            comparePrice > price && (
              <del>{formatPrice(comparePrice)}</del>
            )}
        </div>
      </div>
    </article>
  );
}

function ProductSkeleton() {
  return (
    <div className="catalog-skeleton-grid" aria-label="Loading products">
      {Array.from({ length: 8 }).map((_, index) => (
        <div className="catalog-skeleton-card" key={index}>
          <div className="catalog-skeleton-image" />
          <div className="catalog-skeleton-line" />
          <div className="catalog-skeleton-line short" />
        </div>
      ))}
    </div>
  );
}

export default function CataloguePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { slug } = useParams();

  const initialCategory = slug || searchParams.get("category") || "";

  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);

  const [category, setCategory] = useState(initialCategory);
  const [search, setSearch] = useState(searchParams.get("q") || "");
  const [brand, setBrand] = useState(searchParams.get("brand") || "");
  const [minPrice, setMinPrice] = useState(
    searchParams.get("min_price") || ""
  );
  const [maxPrice, setMaxPrice] = useState(
    searchParams.get("max_price") || ""
  );
  const [inStock, setInStock] = useState(
    searchParams.get("in_stock") === "true"
  );
  const [sort, setSort] = useState(
    searchParams.get("sort") || "newest"
  );
  const [page, setPage] = useState(
    Math.max(1, Number(searchParams.get("page")) || 1)
  );

  const [searchInput, setSearchInput] = useState(
    searchParams.get("q") || ""
  );
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const [loadedRequestKey, setLoadedRequestKey] = useState("");

  const requestParams = useMemo(() => {
    const params = {
      page,
      page_size: PAGE_SIZE,
      sort,
    };

    if (category) params.category_slug = category;
    if (search.trim()) params.q = search.trim();
    if (brand.trim()) params.brand = brand.trim();

    if (minPrice !== "") {
      params.min_price = Number(minPrice);
    }

    if (maxPrice !== "") {
      params.max_price = Number(maxPrice);
    }

    if (inStock) params.in_stock = true;

    return params;
  }, [
    page,
    sort,
    category,
    search,
    brand,
    minPrice,
    maxPrice,
    inStock,
  ]);

  const requestKey = JSON.stringify({
    ...requestParams,
    retryCount,
  });

  const loading = loadedRequestKey !== requestKey;

  const pageTitle = useMemo(() => {
    if (search.trim()) {
      return `Results for "${search.trim()}"`;
    }

    const selectedCategory = categories.find(
      (item) => item.slug === category
    );

    return selectedCategory?.name || "Explore Collections";
  }, [search, category, categories]);

  // Load categories from the backend.
  useEffect(() => {
    let active = true;

    async function fetchCategories() {
      try {
        const data = await getCatalogueCategories();

        if (!active) return;

        const items = Array.isArray(data)
          ? data
          : data?.items || data?.categories || [];

        setCategories(Array.isArray(items) ? items : []);
      } catch {
        if (active) {
          setCategories([]);
        }
      }
    }

    fetchCategories();

    return () => {
      active = false;
    };
  }, []);

  // Load products whenever the applied filters or page changes.
  useEffect(() => {
    let active = true;

    async function fetchProducts() {
      try {
        const data = await getCatalogueProducts(requestParams);

        if (!active) return;

        const items = Array.isArray(data)
          ? data
          : data?.items || data?.products || [];

        const safeItems = Array.isArray(items) ? items : [];
        const resultTotal = Number(data?.total ?? safeItems.length);

        setProducts(safeItems);
        setTotal(resultTotal);
        setTotalPages(
          Math.max(
            1,
            Number(data?.total_pages) ||
              Math.ceil(resultTotal / PAGE_SIZE)
          )
        );
      } catch {
        if (!active) return;

        setProducts([]);
        setTotal(0);
        setTotalPages(1);
      } finally {
        if (active) {
          setLoadedRequestKey(requestKey);
        }
      }
    }

    fetchProducts();

    return () => {
      active = false;
    };
  }, [requestKey, requestParams]);

  // Keep the URL synchronized with the selected filters.
  useEffect(() => {
    const params = {};

    if (category) params.category = category;
    if (search.trim()) params.q = search.trim();
    if (brand.trim()) params.brand = brand.trim();
    if (minPrice !== "") params.min_price = minPrice;
    if (maxPrice !== "") params.max_price = maxPrice;
    if (inStock) params.in_stock = "true";
    if (sort !== "newest") params.sort = sort;
    if (page > 1) params.page = String(page);

    setSearchParams(params, { replace: true });
  }, [
    category,
    search,
    brand,
    minPrice,
    maxPrice,
    inStock,
    sort,
    page,
    setSearchParams,
  ]);

  // Debounce search input to avoid sending a request for every keystroke.
  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      setSearch(searchInput);
      setPage(1);
    }, 350);

    return () => {
      window.clearTimeout(timeoutId);
    };
  }, [searchInput]);

  function applyFilters(event) {
    event.preventDefault();
    setPage(1);
    setFiltersOpen(false);
  }

  function clearFilters() {
    setCategory("");
    setSearch("");
    setSearchInput("");
    setBrand("");
    setMinPrice("");
    setMaxPrice("");
    setInStock(false);
    setSort("newest");
    setPage(1);
    setFiltersOpen(false);
  }

  function handleSearch(event) {
    event.preventDefault();
    setSearch(searchInput.trim());
    setSearchInput(searchInput.trim());
    setPage(1);
  }

  function retryLoading() {
    setRetryCount((value) => value + 1);
  }

  const hasError =
    !loading &&
    loadedRequestKey === requestKey &&
    products.length === 0 &&
    total === 0;

  return (
    <main className="catalogue-page">
      <section className="catalogue-heading">
        <div className="catalogue-heading-inner">
          <div>
            <span className="catalogue-eyebrow">
              THE NEXORA COLLECTION
            </span>

            <h1>{pageTitle}</h1>

            <p>
              Discover products selected for modern everyday living.
            </p>
          </div>

          <form className="catalogue-search" onSubmit={handleSearch}>
            <Search size={18} />

            <input
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Search products..."
              aria-label="Search products"
            />

            {searchInput && (
              <button
                type="button"
                onClick={() => {
                  setSearchInput("");
                  setSearch("");
                  setPage(1);
                }}
                aria-label="Clear search"
              >
                <X size={16} />
              </button>
            )}

            <button type="submit" aria-label="Submit search">
              <ArrowRight size={18} />
            </button>
          </form>
        </div>
      </section>

      <section className="catalogue-content">
        <div className="catalogue-toolbar">
          <span className="catalogue-result-count">
            {loading ? "Finding products..." : `${total} products`}
          </span>

          <div className="catalogue-toolbar-actions">
            <button
              type="button"
              className="catalogue-filter-toggle"
              onClick={() => setFiltersOpen((value) => !value)}
              aria-expanded={filtersOpen}
            >
              <SlidersHorizontal size={16} />
              Filters
            </button>

            <label className="catalogue-sort">
              <span>Sort by</span>

              <select
                value={sort}
                onChange={(event) => {
                  setSort(event.target.value);
                  setPage(1);
                }}
              >
                {SORT_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </div>

        <div className="catalogue-layout">
          <aside
            className={`catalogue-sidebar ${
              filtersOpen ? "filters-open" : ""
            }`}
          >
            <div className="catalogue-sidebar-heading">
              <h2>Filters</h2>

              <button
                type="button"
                onClick={() => setFiltersOpen(false)}
                aria-label="Close filters"
              >
                <X size={18} />
              </button>
            </div>

            <form onSubmit={applyFilters}>
              <div className="catalogue-filter-group">
                <h3>Category</h3>

                <select
                  value={category}
                  onChange={(event) => {
                    setCategory(event.target.value);
                    setPage(1);
                  }}
                >
                  <option value="">All categories</option>

                  {categories
                    .filter((item) => item.is_active !== false)
                    .map((item) => (
                      <option key={item.id} value={item.slug}>
                        {item.name}
                      </option>
                    ))}
                </select>
              </div>

              <div className="catalogue-filter-group">
                <h3>Price range (₹)</h3>

                <div className="catalogue-price-fields">
                  <input
                    type="number"
                    min="0"
                    placeholder="Minimum"
                    value={minPrice}
                    onChange={(event) => {
                      setMinPrice(event.target.value);
                      setPage(1);
                    }}
                  />

                  <input
                    type="number"
                    min="0"
                    placeholder="Maximum"
                    value={maxPrice}
                    onChange={(event) => {
                      setMaxPrice(event.target.value);
                      setPage(1);
                    }}
                  />
                </div>
              </div>

              <div className="catalogue-filter-group">
                <h3>Brand</h3>

                <input
                  type="text"
                  placeholder="Enter brand"
                  value={brand}
                  onChange={(event) => {
                    setBrand(event.target.value);
                    setPage(1);
                  }}
                />
              </div>

              <label className="catalogue-stock-filter">
                <input
                  type="checkbox"
                  checked={inStock}
                  onChange={(event) => {
                    setInStock(event.target.checked);
                    setPage(1);
                  }}
                />

                Show available products only
              </label>

              <button className="catalogue-apply-button" type="submit">
                Apply filters <ArrowUpRight size={16} />
              </button>

              <button
                className="catalogue-clear-button"
                type="button"
                onClick={clearFilters}
              >
                Clear all filters
              </button>
            </form>
          </aside>

          <div className="catalogue-results">
            {loading ? (
              <ProductSkeleton />
            ) : hasError ? (
              <div className="catalogue-state">
                <h2>Something went wrong</h2>

                <p>
                  We couldn't load the products right now. Please try again.
                </p>

                <button type="button" onClick={retryLoading}>
                  Try again
                </button>
              </div>
            ) : products.length === 0 ? (
              <div className="catalogue-state">
                <Filter size={30} />

                <h2>No products found</h2>

                <p>
                  Try changing your search or removing some filters.
                </p>

                <button type="button" onClick={clearFilters}>
                  Clear filters
                </button>
              </div>
            ) : (
              <>
                <div className="catalogue-product-grid">
                  {products.map((product) => (
                    <ProductCard
                      key={product.id}
                      product={product}
                    />
                  ))}
                </div>

                {totalPages > 1 && (
                  <nav
                    className="catalogue-pagination"
                    aria-label="Product pages"
                  >
                    <button
                      type="button"
                      disabled={page <= 1}
                      onClick={() =>
                        setPage((value) => Math.max(1, value - 1))
                      }
                    >
                      <ArrowLeft size={16} />
                      Previous
                    </button>

                    <span>
                      Page {page} of {totalPages}
                    </span>

                    <button
                      type="button"
                      disabled={page >= totalPages}
                      onClick={() =>
                        setPage((value) =>
                          Math.min(totalPages, value + 1)
                        )
                      }
                    >
                      Next
                      <ArrowRight size={16} />
                    </button>
                  </nav>
                )}
              </>
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
