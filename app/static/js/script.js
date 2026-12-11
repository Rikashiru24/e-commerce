
const products = [
    {
        id: 1,
        name: "Classic T-Shirt",
        category: "Fashion",
        price: 399,
        stock: 15,
        deal: true
    },
    {
        id: 2,
        name: "Wireless Headphones",
        category: "Electronics",
        price: 1299,
        stock: 10,
        deal: false
    },
    {
        id: 3,
        name: "Everyday Bag",
        category: "Accessories",
        price: 599,
        stock: 8,
        deal: true
    },
    {
        id: 4,
        name: "Home Decor",
        category: "Home",
        price: 249,
        stock: 12,
        deal: false
    },
    {
        id: 5,
        name: "Daily Body Lotion",
        category: "Beauty",
        price: 349,
        stock: 0,
        deal: false
    },
    {
        id: 6,
        name: "Classic Watch",
        category: "Accessories",
        price: 899,
        stock: 5,
        deal: false
    }
];

const productGrid = document.getElementById("product-grid");
const productResults = document.getElementById("product-results");
const searchInput = document.getElementById("search-input");
const searchForm = document.getElementById("search-form");
const priceRange = document.getElementById("price-range");
const priceValue = document.getElementById("price-value");
const sortProducts = document.getElementById("sort-products");
const emptyState = document.getElementById("empty-state");
const sectionTitle = document.getElementById("section-title");
const dealsLink = document.getElementById("deals-link");

let dealsOnly = false;

function formatPrice(price) {
    return new Intl.NumberFormat("en-PH", {
        style: "currency",
        currency: "PHP"
    }).format(price);
}

function renderProducts(items) {
    productGrid.innerHTML = "";

    items.forEach(product => {
        const card = document.createElement("article");

        card.className = "product-card";

        card.innerHTML = `
            <div class="product-image">
                ${product.deal
                    ? '<span class="deal-tag">Deal</span>'
                    : ''}
            </div>

            <div class="product-info">

                <span class="product-category">
                    ${product.category}
                </span>

                <h3 class="product-name">
                    ${product.name}
                </h3>

                <p class="product-price">
                    ${formatPrice(product.price)}
                </p>

                <p class="stock-status ${product.stock === 0 ? "unavailable" : ""}">
                    ${product.stock > 0 ? "In Stock" : "Out of Stock"}
                </p>

                ${product.stock > 0
                    ? '<a href="login.html" class="add-cart-btn">Add to Cart</a>'
                    : '<button class="add-cart-btn" disabled>Out of Stock</button>'
                }

            </div>
        `;

        productGrid.appendChild(card);
    });

    productResults.textContent =
        `Showing ${items.length} of ${products.length} products`;

    emptyState.hidden = items.length !== 0;
}

function filterProducts() {
    const search = searchInput.value.toLowerCase().trim();

    const selectedCategories = Array.from(
        document.querySelectorAll('input[name="category"]:checked')
    ).map(input => input.value);

    const selectedAvailability = Array.from(
        document.querySelectorAll('input[name="availability"]:checked')
    ).map(input => input.value);

    const maxPrice = Number(priceRange.value);

    let filtered = products.filter(product => {
        const matchesSearch =
            product.name.toLowerCase().includes(search) ||
            product.category.toLowerCase().includes(search);

        const matchesCategory =
            selectedCategories.length === 0 ||
            selectedCategories.includes(product.category);

        const availability =
            product.stock > 0 ? "in-stock" : "out-of-stock";

        const matchesAvailability =
            selectedAvailability.length === 0 ||
            selectedAvailability.includes(availability);

        const matchesPrice = product.price <= maxPrice;

        const matchesDeals = !dealsOnly || product.deal;

        return matchesSearch &&
            matchesCategory &&
            matchesAvailability &&
            matchesPrice &&
            matchesDeals;
    });

    if (sortProducts.value === "low") {
        filtered.sort((a, b) => a.price - b.price);
    }

    if (sortProducts.value === "high") {
        filtered.sort((a, b) => b.price - a.price);
    }

    if (sortProducts.value === "name") {
        filtered.sort((a, b) => a.name.localeCompare(b.name));
    }

    renderProducts(filtered);
}

function resetFilters() {
    searchInput.value = "";
    priceRange.value = 5000;
    priceValue.textContent = formatPrice(5000);
    sortProducts.value = "default";

    dealsOnly = false;

    sectionTitle.textContent = "All Products";

    document.querySelectorAll(".sidebar input[type='checkbox']")
        .forEach(input => {
            input.checked = false;
        });

    filterProducts();
}

searchInput.addEventListener("input", filterProducts);

searchForm.addEventListener("submit", event => {
    event.preventDefault();

    filterProducts();

    document.getElementById("products").scrollIntoView();
});

document.querySelectorAll(".sidebar input[type='checkbox']")
    .forEach(input => {
        input.addEventListener("change", filterProducts);
    });

priceRange.addEventListener("input", () => {
    priceValue.textContent = formatPrice(Number(priceRange.value));

    filterProducts();
});

sortProducts.addEventListener("change", filterProducts);

dealsLink.addEventListener("click", () => {
    resetFilters();

    dealsOnly = true;

    sectionTitle.textContent = "Special Deals";

    filterProducts();
});

document.getElementById("apply-filters")
    .addEventListener("click", () => {
        filterProducts();

        document.getElementById("products").scrollIntoView();
    });

document.getElementById("reset-filters")
    .addEventListener("click", resetFilters);

document.getElementById("clear-results")
    .addEventListener("click", resetFilters);

priceValue.textContent = formatPrice(Number(priceRange.value));

renderProducts(products);

// Authentication

const accountLink = document.getElementById("account-link");
const token = sessionStorage.getItem("authToken");

if (accountLink && token) {

    fetch("/shop/profile", {
        method: "GET",
        headers: {
            "Authorization": `Bearer ${token}`
        }
    })
    .then(response => {
        if (!response.ok) {
            throw new Error("Failed to retrieve customer profile.");
        }

        return response.json();
    })
    .then(data => {
        console.log(data);
        accountLink.textContent = `Hello, ${data.first_name}!`;
    })
    .catch(error => {
        console.error("Error fetching profile:", error);
    });

}


// ACCOUNT DROPDOWN

const accountButton = document.getElementById("account-button");
const accountDropdown = document.getElementById("account-dropdown");

if (accountButton && accountDropdown) {

    accountButton.addEventListener("click", (event) => {
        event.stopPropagation();

        const isOpen =
            accountButton.getAttribute("aria-expanded") === "true";

        accountButton.setAttribute("aria-expanded", String(!isOpen));
        accountDropdown.hidden = isOpen;
    });

    document.addEventListener("click", (event) => {

        if (!event.target.closest(".account-menu")) {
            accountDropdown.hidden = true;
            accountButton.setAttribute("aria-expanded", "false");
        }

    });

    document.addEventListener("keydown", (event) => {

        if (event.key === "Escape") {
            accountDropdown.hidden = true;
            accountButton.setAttribute("aria-expanded", "false");
        }

    });

}



const logoutButton = document.getElementById("logout-button");

if (logoutButton) {

    logoutButton.addEventListener("click", () => {

        sessionStorage.removeItem("authToken");

        window.location.href = logoutButton.dataset.loginUrl;

    });

}
