
import { useEffect, useMemo, useState } from "react";
import {
  ShoppingCart,
  Search,
  Menu,
  X,
  Plus,
  Minus,
  Trash2,
  ArrowRight,
  LoaderCircle,
  Package,
} from "lucide-react";

import localProducts from "./data/products";
import "./App.css";

const API_URL = "http://127.0.0.1:5000/api/products";
const PAGE_SIZE = 20;

const originalProducts = new Map(
  localProducts.map((product) => [
    String(product.id),
    product,
  ])
);

function getProductImage(product) {
  const original = originalProducts.get(String(product.id));

  // Prefer the private S3 URL returned by Flask.
  if (product.image_url) {
    return product.image_url;
  }

  // Keep the original eight product images.
  if (original?.image) {
    return original.image;
  }

  // No invented image URLs for products without uploaded images.
  return "";
}

function App() {
  const [products, setProducts] = useState([]);
  const [cart, setCart] = useState([]);
  const [search, setSearch] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("All");

  const [cartOpen, setCartOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [lastKey, setLastKey] = useState(null);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const fetchProducts = async (reset = false) => {
    if (loading) return;

    setLoading(true);
    setError("");

    try {
      let url = `${API_URL}?limit=${PAGE_SIZE}`;

      if (!reset && lastKey) {
        url += `&last_key=${encodeURIComponent(lastKey)}`;
      }

      const response = await fetch(url);

      if (!response.ok) {
        throw new Error(`Server returned ${response.status}`);
      }

      const data = await response.json();

      if (
        data.status !== "success" ||
        !Array.isArray(data.products)
      ) {
        throw new Error("Invalid response from Flask API");
      }

      const formattedProducts = data.products.map((product) => ({
        ...product,
        id: String(product.id),
        price: Number(product.price) || 100,
        image: getProductImage(product),
      }));

      setProducts((previous) =>
        reset
          ? formattedProducts
          : [...previous, ...formattedProducts]
      );

      setLastKey(data.last_key || null);
      setHasMore(Boolean(data.has_more));

    } catch (err) {
      console.error("Product loading error:", err);
      setError(
        "Unable to load products. Please check your Flask backend."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProducts(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const categories = useMemo(() => {
    return [
      "All",
      ...new Set(
        products
          .map((product) => product.category)
          .filter(Boolean)
      ),
    ];
  }, [products]);

  const filteredProducts = useMemo(() => {
    return products.filter((product) => {
      const matchesCategory =
        selectedCategory === "All" ||
        product.category === selectedCategory;

      const searchText = search.toLowerCase();

      const matchesSearch =
        product.name?.toLowerCase().includes(searchText) ||
        product.category?.toLowerCase().includes(searchText) ||
        product.description?.toLowerCase().includes(searchText);

      return matchesCategory && matchesSearch;
    });
  }, [products, search, selectedCategory]);

  const addToCart = (product) => {
    setCart((previous) => {
      const existing = previous.find(
        (item) => String(item.id) === String(product.id)
      );

      if (existing) {
        return previous.map((item) =>
          String(item.id) === String(product.id)
            ? { ...item, quantity: item.quantity + 1 }
            : item
        );
      }

      return [...previous, { ...product, quantity: 1 }];
    });

    setCartOpen(true);
  };

  const increaseQuantity = (id) => {
    setCart((previous) =>
      previous.map((item) =>
        String(item.id) === String(id)
          ? { ...item, quantity: item.quantity + 1 }
          : item
      )
    );
  };

  const decreaseQuantity = (id) => {
    setCart((previous) =>
      previous
        .map((item) =>
          String(item.id) === String(id)
            ? { ...item, quantity: item.quantity - 1 }
            : item
        )
        .filter((item) => item.quantity > 0)
    );
  };

  const removeFromCart = (id) => {
    setCart((previous) =>
      previous.filter(
        (item) => String(item.id) !== String(id)
      )
    );
  };

  const cartCount = cart.reduce(
    (total, item) => total + item.quantity,
    0
  );

  const cartTotal = cart.reduce(
    (total, item) => total + item.price * item.quantity,
    0
  );

  const formatPrice = (amount) =>
    `₹${Number(amount).toLocaleString("en-IN")}`;

  const handleCheckout = () => {
    alert(
      "Checkout will be implemented in the payment phase."
    );
  };

  const handleImageError = (event) => {
    event.currentTarget.onerror = null;
    event.currentTarget.style.display = "none";
  };

  return (
    <div className="app">

      <header className="navbar">
        <div className="nav-container">

          <a className="logo" href="#home">
            <Package size={27} />
            <span>HOMIE STORE</span>
          </a>

          <nav
            className={`nav-links ${
              mobileMenuOpen ? "active" : ""
            }`}
          >
            <a href="#home" onClick={() => setMobileMenuOpen(false)}>
              Home
            </a>

            <a href="#products" onClick={() => setMobileMenuOpen(false)}>
              Products
            </a>

            <a href="#categories" onClick={() => setMobileMenuOpen(false)}>
              Categories
            </a>
          </nav>

          <div className="nav-actions">

            <button
              className="cart-button"
              onClick={() => setCartOpen(true)}
              aria-label="Open cart"
            >
              <ShoppingCart size={22} />
              <span>Cart</span>
              <span className="cart-count">{cartCount}</span>
            </button>

            <button
              className="menu-button"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              aria-label="Toggle menu"
            >
              {mobileMenuOpen ? <X /> : <Menu />}
            </button>

          </div>
        </div>
      </header>

      <section className="hero" id="home">
        <div className="hero-content">
          <p className="hero-label">WELCOME TO HOMIE STORE</p>

          <h1>Make Your Home Beautiful</h1>

          <p>
            Discover stylish home decorations,
            furniture, kitchen accessories, and more.
          </p>

          <a href="#products" className="hero-button">
            Explore Products
            <ArrowRight size={18} />
          </a>
        </div>
      </section>

      <section className="category-section" id="categories">
        <div className="section-heading">
          <p>EXPLORE OUR COLLECTION</p>
          <h2>Shop by Category</h2>
        </div>

        <div className="category-list">
          {categories.map((category) => (
            <button
              key={category}
              className={
                selectedCategory === category
                  ? "category-button selected"
                  : "category-button"
              }
              onClick={() => setSelectedCategory(category)}
            >
              {category}
            </button>
          ))}
        </div>
      </section>

      <main className="products-section" id="products">

        <div className="products-heading">
          <div>
            <p>OUR COLLECTION</p>
            <h2>Explore Products</h2>

            <span>
              Showing {filteredProducts.length} of{" "}
              {products.length} loaded products
            </span>
          </div>

          <div className="search-box">
            <Search size={19} />

            <input
              type="text"
              placeholder="Search products..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />

            {search && (
              <button
                onClick={() => setSearch("")}
                aria-label="Clear search"
              >
                <X size={17} />
              </button>
            )}
          </div>
        </div>

        {error && (
          <div className="error-message">
            {error}

            <button onClick={() => fetchProducts(true)}>
              Try again
            </button>
          </div>
        )}

        <div className="product-grid">
          {filteredProducts.map((product) => (
            <article className="product-card" key={product.id}>

              <div className="product-image">
                {product.image ? (
                  <img
                    src={product.image}
                    alt={product.name}
                    loading="lazy"
                    onError={handleImageError}
                  />
                ) : (
                  <div className="image-placeholder">
                    <Package size={42} />
                    <span>Image coming soon</span>
                  </div>
                )}
              </div>

              <div className="product-info">

                <span className="product-category">
                  {product.category}
                </span>

                <h3>{product.name}</h3>

                <p>{product.description}</p>

                <div className="product-bottom">

                  <strong>{formatPrice(product.price)}</strong>

                  <button
                    className="add-cart-button"
                    onClick={() => addToCart(product)}
                  >
                    <Plus size={17} />
                    Add to Cart
                  </button>

                </div>
              </div>
            </article>
          ))}
        </div>

        {!loading &&
          filteredProducts.length === 0 &&
          !error && (
            <div className="empty-products">
              <Package size={35} />
              <h3>No products found</h3>
              <p>Try another search or category.</p>
            </div>
          )}

        <div className="load-more-container">

          {loading ? (
            <p className="loading-text">
              <LoaderCircle
                className="loading-icon"
                size={20}
              />
              Loading products...
            </p>
          ) : hasMore ? (
            <button
              className="load-more-button"
              onClick={() => fetchProducts(false)}
            >
              Load More Products
            </button>
          ) : products.length > 0 ? (
            <p className="all-loaded">
              You have reached the end of the products.
            </p>
          ) : null}

        </div>
      </main>

      {cartOpen && (
        <div
          className="cart-overlay"
          onClick={() => setCartOpen(false)}
        >
          <aside
            className="cart-drawer"
            onClick={(event) => event.stopPropagation()}
          >

            <div className="cart-header">
              <div>
                <h2>Your Cart</h2>
                <p>{cartCount} items</p>
              </div>

              <button
                className="close-cart"
                onClick={() => setCartOpen(false)}
                aria-label="Close cart"
              >
                <X size={24} />
              </button>
            </div>

            {cart.length === 0 ? (
              <div className="empty-cart">
                <ShoppingCart size={48} />
                <h3>Your cart is empty</h3>
                <p>Add products to get started.</p>

                <button onClick={() => setCartOpen(false)}>
                  Continue Shopping
                </button>
              </div>
            ) : (
              <>
                <div className="cart-items">

                  {cart.map((item) => (
                    <div className="cart-item" key={item.id}>

                      {item.image ? (
                        <img
                          src={item.image}
                          alt={item.name}
                          onError={handleImageError}
                        />
                      ) : (
                        <div className="cart-image-placeholder">
                          <Package size={25} />
                        </div>
                      )}

                      <div className="cart-item-details">
                        <h3>{item.name}</h3>

                        <p>{formatPrice(item.price)}</p>

                        <div className="quantity-controls">

                          <button
                            onClick={() => decreaseQuantity(item.id)}
                            aria-label="Decrease quantity"
                          >
                            <Minus size={15} />
                          </button>

                          <span>{item.quantity}</span>

                          <button
                            onClick={() => increaseQuantity(item.id)}
                            aria-label="Increase quantity"
                          >
                            <Plus size={15} />
                          </button>

                        </div>
                      </div>

                      <div className="cart-item-right">

                        <strong>
                          {formatPrice(item.price * item.quantity)}
                        </strong>

                        <button
                          className="remove-button"
                          onClick={() => removeFromCart(item.id)}
                          aria-label="Remove product"
                        >
                          <Trash2 size={17} />
                        </button>

                      </div>
                    </div>
                  ))}

                </div>

                <div className="cart-footer">

                  <div className="cart-total">
                    <span>Total</span>
                    <strong>{formatPrice(cartTotal)}</strong>
                  </div>

                  <button
                    className="checkout-button"
                    onClick={handleCheckout}
                  >
                    Proceed to Checkout
                    <ArrowRight size={18} />
                  </button>

                  <p>
                    Checkout and payment will be available
                    in the payment phase.
                  </p>

                </div>
              </>
            )}

          </aside>
        </div>
      )}

      <footer className="footer">
        <h2>HOMIE STORE</h2>

        <p>
          Make your home beautiful, one product at a time.
        </p>

        <span>
          © {new Date().getFullYear()} HOMIE STORE.
          All rights reserved.
        </span>
      </footer>

    </div>
  );
}

export default App;
