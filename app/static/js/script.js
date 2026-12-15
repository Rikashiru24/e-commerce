
document.addEventListener("DOMContentLoaded", () => {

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
