
document.addEventListener("DOMContentLoaded", () => {

const searchInput = document.getElementById("search-input");
const productGrid = document.getElementById("product-grid");

if (searchInput && productGrid) {

    const productCards = Array.from(
        productGrid.querySelectorAll(".product-card")
    );

    const productResults = document.getElementById("product-results");
    const liveEmptyState = document.getElementById("live-empty-state");
    const sectionTitle = document.getElementById("section-title");
    const initialSearchTerm = searchInput.defaultValue.trim().toLowerCase();

    const initialSectionTitle = sectionTitle
        ? sectionTitle.textContent.trim()
        : "All Products";

    function filterProducts() {

        const searchTerm = searchInput.value.trim().toLowerCase();

        let visibleCount = 0;

        productCards.forEach((card) => {

            const productName =
                card.querySelector(".product-name")?.textContent.toLowerCase() || "";

            const productCategory =
                card.querySelector(".product-category")?.textContent.toLowerCase() || "";

            const matches = searchTerm === initialSearchTerm
                || productName.includes(searchTerm)
                || productCategory.includes(searchTerm);

            card.hidden = !matches;

            if (matches) {
                visibleCount++;
            }

        });

        if (productResults) {
            productResults.textContent =
                `Showing ${visibleCount} ${visibleCount === 1 ? "product" : "products"}`;
        }

        if (liveEmptyState) {
            liveEmptyState.hidden = visibleCount !== 0;
        }

        if (sectionTitle) {
            sectionTitle.textContent =
                searchTerm ? "Search Results" : initialSectionTitle;
        }

    }

    searchInput.addEventListener("input", filterProducts);

    filterProducts();

}

    // PRESERVE SCROLL POSITION WHEN APPLYING FILTERS

const filterForm = document.getElementById("filter-form");

if (filterForm) {

    filterForm.addEventListener("submit", () => {

        sessionStorage.setItem(
            "filterScrollPosition",
            window.scrollY
        );

    });

}

// RESTORE SCROLL POSITION AFTER RELOAD

const savedPosition = sessionStorage.getItem("filterScrollPosition");

if (savedPosition !== null) {

    sessionStorage.removeItem("filterScrollPosition");

    window.addEventListener("load", () => {

        window.scrollTo({
            top: Number(savedPosition),
            behavior: "instant"
        });

    });

}


        const priceRange = document.getElementById("price-range");
        const priceValue = document.getElementById("price-value");

        function formatPrice(price) {
            return new Intl.NumberFormat("en-PH", {
                style: "currency",
                currency: "PHP",
                maximumFractionDigits: 0
            }).format(price);
        }

        if (priceRange && priceValue) {

            priceValue.textContent = formatPrice(priceRange.value);

            priceRange.addEventListener("input", () => {
                priceValue.textContent = formatPrice(priceRange.value);
            });

        }


    // RESTORE PAGE SCROLL POSITION

    const savedScrollPosition = sessionStorage.getItem("shopScrollPosition");

    if (savedScrollPosition !== null) {

        sessionStorage.removeItem("shopScrollPosition");

        window.requestAnimationFrame(() => {
            window.scrollTo({
                top: Number(savedScrollPosition),
                behavior: "instant"
            });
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

});
