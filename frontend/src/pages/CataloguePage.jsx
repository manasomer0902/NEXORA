
import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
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
  if (value === null || value === undefined) return "Price unavailable";

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(value));
}

function ProductCard({ product }) {
  const image =
    product.primary_image_url ||
    product.image_url ||
    product.images?.[0]?.image_url;

  const price = product.price;
  const comparePrice = product.compare_at_price;
  const available =
    product.is_available !== false &&
    product.stock_quantity !== 0;

  return (
    <article className="catalog-product-card">
      <a
        href={`/product/${product.slug}`}
        className="catalog-product-image"
      >
        {image ? (
          <img src={image} alt={product.name} loading="lazy" />
        ) : (
          <div className="catalog-image-placeholder">
            Product image unavailable
          </div>
        )}

        {product.badge && (
          <span className="catalog-product-badge">
            {product.badge}
          </span>
        )}

        {!available && (
          <span className="catalog-stock-badge">
            Out of stock
          </span>
        )}

        <span className="catalog-image-arrow">
          <ArrowUpRight size={18} />
        </span>
      </a>

      <div className="catalog-product-details">
        {product.category_name && (
          <span className="catalog-product-category">
            {product.category_name}
          </span>
        )}

        <a href={`/product/${product.slug}`}>
          <h3>{product.name}</h3>
        </a>

        <div className="catalog-product-prices">
          <strong>{formatPrice(price)}</strong>
          {comparePrice > price && (
            <del>{formatPrice(comparePrice)}</del>
          )}
        </div>
      </div>
    </article>
  );
}

function ProductSkeleton() {
  return (
    <div className="catalog-skeleton-grid">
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

  const initialCategory = searchParams.get("category") || "";
  const initialSearch = searchParams.get("q") || "";

  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);

  const [category, setCategory] = useState(initialCategory);
  const [search, setSearch] = useState(initialSearch);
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

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [filtersOpen, setFiltersOpen] = useState(false);

  const pageTitle = useMemo(() => {
    if (search.trim()) return `Results for "${search.trim()}"`;

    const selected = categories.find(
      (item) => item.slug === category
    );

    return selected?.name || "Explore Collections";
  }, [search, category, categories]);

  useEffect(() => {
    let active = true;

    getCatalogueCategories()
      .then((data) => {
        if (active) {
          setCategories(
            Array.isArray(data) ? data : data.items || data.categories || []
          );
        }
      })
      .catch(() => {
        if (active) setCategories([]);
      });

    return () => {
      active = false;
    };
  }, []);

  const loadProducts = useCallback(async () => {
    setLoading(true);
    setError(false);

    const params = {
      page,
      page_size: PAGE_SIZE,
      sort,
    };

    if (category) params.category_slug = category;
    if (search.trim()) params.q = search.trim();
    if (brand.trim()) params.brand = brand.trim();
    if (minPrice !== "") params.min_price = Number(minPrice);
    if (maxPrice !== "") params.max_price = Number(maxPrice);
    if (inStock) params.in_stock = true;

    try {
      const data = await getCatalogueProducts(params);

      const items = Array.isArray(data)
        ? data
        : data.items || data.products || [];

      setProducts(items);
      setTotal(Number(data.total ?? items.length));
      setTotalPages(
        Math.max(
          1,
          Number(data.total_pages) ||
            Math.ceil(Number(data.total ?? items.length) / PAGE_SIZE)
        )
      );
    } catch {
      setProducts([]);
      setTotal(0);
      setTotalPages(1);
      setError(true);
    } finally {
      setLoading(false);
    }
  }, [category, search, brand, minPrice, maxPrice, inStock, sort, page]);

  useEffect(() => {
    loadProducts();
  }, [loadProducts]);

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

  function applyFilters(event) {
    event.preventDefault();
    setPage(1);
    setFiltersOpen(false);
    loadProducts();
  }

  function clearFilters() {
    setCategory("");
    setBrand("");
    setMinPrice("");
    setMaxPrice("");
    setInStock(false);
    setSort("newest");
    setPage(1);
  }

  function handleSearch(event) {
    event.preventDefault();
    setPage(1);
  }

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
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search products..."
              aria-label="Search products"
            />
            {search && (
              <button
                type="button"
                onClick={() => {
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
              className="catalogue-filter-toggle"
              onClick={() => setFiltersOpen((value) => !value)}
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
                  onChange={(event) => setCategory(event.target.value)}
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
                    onChange={(event) => setMinPrice(event.target.value)}
                  />
                  <input
                    type="number"
                    min="0"
                    placeholder="Maximum"
                    value={maxPrice}
                    onChange={(event) => setMaxPrice(event.target.value)}
                  />
                </div>
              </div>

              <div className="catalogue-filter-group">
                <h3>Brand</h3>
                <input
                  type="text"
                  placeholder="Enter brand"
                  value={brand}
                  onChange={(event) => setBrand(event.target.value)}
                />
              </div>

              <label className="catalogue-stock-filter">
                <input
                  type="checkbox"
                  checked={inStock}
                  onChange={(event) => setInStock(event.target.checked)}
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
            ) : error ? (
              <div className="catalogue-state">
                <h2>Something went wrong</h2>
                <p>We couldn't load the products right now.</p>
                <button onClick={loadProducts}>Try again</button>
              </div>
            ) : products.length === 0 ? (
              <div className="catalogue-state">
                <Filter size={30} />
                <h2>No products found</h2>
                <p>
                  Try changing your search or removing some filters.
                </p>
                <button onClick={clearFilters}>Clear filters</button>
              </div>
            ) : (
              <>
                <div className="catalogue-product-grid">
                  {products.map((product) => (
                    <ProductCard key={product.id} product={product} />
                  ))}
                </div>

                {totalPages > 1 && (
                  <nav
                    className="catalogue-pagination"
                    aria-label="Product pages"
                  >
                    <button
                      disabled={page <= 1}
                      onClick={() => setPage((value) => value - 1)}
                    >
                      <ArrowLeft size={16} /> Previous
                    </button>

                    <span>
                      Page {page} of {totalPages}
                    </span>

                    <button
                      disabled={page >= totalPages}
                      onClick={() => setPage((value) => value + 1)}
                    >
                      Next <ArrowRight size={16} />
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
