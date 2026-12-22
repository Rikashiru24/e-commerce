
document.addEventListener("DOMContentLoaded", () => {
    const toast = document.getElementById("admin-toast");
    let toastTimeout;

    function showToast(message) {
        if (!toast) {
            window.alert(message);
            return;
        }

        toast.textContent = message;
        toast.classList.add("show");
        window.clearTimeout(toastTimeout);

        toastTimeout = window.setTimeout(() => {
            toast.classList.remove("show");
        }, 3500);
    }

    function openModal(modal) {
        if (modal && !modal.open) {
            modal.showModal();
        }
    }

    function closeModal(modal) {
        if (modal && modal.open) {
            modal.close();
        }
    }

    document.querySelectorAll("[data-close-modal]").forEach(button => {
        button.addEventListener("click", () => {
            closeModal(button.closest("dialog"));
        });
    });

    document.querySelectorAll("dialog").forEach(modal => {
        modal.addEventListener("click", event => {
            if (event.target === modal) {
                closeModal(modal);
            }
        });
    });

    function previewLocalImage(file, preview, placeholder, previousUrl) {
        if (previousUrl) {
            URL.revokeObjectURL(previousUrl);
        }

        if (!preview || !placeholder) {
            return null;
        }

        if (!file) {
            preview.removeAttribute("src");
            preview.hidden = true;
            placeholder.hidden = false;
            return null;
        }

        const imageUrl = URL.createObjectURL(file);
        preview.src = imageUrl;
        preview.hidden = false;
        placeholder.hidden = true;
        return imageUrl;
    }

    function showStoredImage(image, preview, placeholder) {
        if (!preview || !placeholder) {
            return;
        }

        if (!image) {
            preview.removeAttribute("src");
            preview.hidden = true;
            placeholder.hidden = false;
            return;
        }

        const imageUrl = image.startsWith("http")
            ? image
            : `/static/images/${encodeURIComponent(image)}`;

        preview.src = imageUrl;
        preview.hidden = false;
        placeholder.hidden = true;

        preview.onerror = () => {
            preview.removeAttribute("src");
            preview.hidden = true;
            placeholder.hidden = false;
        };
    }

    function validateImageFile(file) {
        if (!file) {
            return true;
        }

        const allowedTypes = ["image/png", "image/jpeg", "image/webp"];

        if (!allowedTypes.includes(file.type)) {
            showToast("Please select a PNG, JPG, JPEG, or WEBP image.");
            return false;
        }

        return true;
    }

    function bindDropzone(dropzone, input) {
        if (!dropzone || !input) {
            return;
        }

        ["dragenter", "dragover"].forEach(eventName => {
            dropzone.addEventListener(eventName, event => {
                event.preventDefault();
                dropzone.classList.add("drag-over");
            });
        });

        ["dragleave", "drop"].forEach(eventName => {
            dropzone.addEventListener(eventName, event => {
                event.preventDefault();
                dropzone.classList.remove("drag-over");
            });
        });

        dropzone.addEventListener("drop", event => {
            const file = event.dataTransfer?.files?.[0];

            if (!file) {
                return;
            }

            if (!validateImageFile(file)) {
                return;
            }

            const transfer = new DataTransfer();
            transfer.items.add(file);
            input.files = transfer.files;
            input.dispatchEvent(new Event("change", { bubbles: true }));
        });
    }

    function bindPreviewOnlyForm(form, message) {
        if (!form || form.dataset.previewOnly !== "true") {
            return;
        }

        form.addEventListener("submit", event => {
            event.preventDefault();
            showToast(message);
        });
    }

    // CATEGORY MANAGEMENT
const categorySelect = document.getElementById("category-name");
const newCategoryField = document.getElementById("new-category-field");
const newCategoryInput = document.getElementById("new-category");

    const addCategoryModal = document.getElementById("add-category-modal");
    const editCategoryModal = document.getElementById("edit-category-modal");
    const deleteCategoryModal = document.getElementById("delete-category-modal");

    const openAddCategoryButton = document.getElementById("open-add-category");
    const addCategoryInput = document.getElementById("new-category-name");
    const editCategoryInput = document.getElementById("edit-category-name");
    const deleteCategoryName = document.getElementById("delete-category-name");

    const categorySearchInput = document.getElementById("category-search");
    const categoryRows = Array.from(
        document.querySelectorAll(".category-row")
    );

    const categorySearchEmpty = document.getElementById("category-search-empty");

    if (openAddCategoryButton) {
        openAddCategoryButton.addEventListener("click", () => {
            openModal(addCategoryModal);
            window.setTimeout(() => addCategoryInput?.focus(), 50);
        });
    }

    if (categorySelect && newCategoryField && newCategoryInput) {

    function toggleNewCategory() {

        const isNew = categorySelect.value === "new";

        newCategoryField.hidden = !isNew;
        newCategoryInput.disabled = !isNew;
        newCategoryInput.required = isNew;

        if (!isNew) {
            newCategoryInput.value = "";
        }
    }

    categorySelect.addEventListener("change", toggleNewCategory);

    toggleNewCategory();
}

    document.querySelectorAll(".edit-category").forEach(button => {
        button.addEventListener("click", () => {
            if (editCategoryInput) {
                editCategoryInput.value = button.dataset.categoryName || "";
            }

            openModal(editCategoryModal);
            editCategoryInput?.focus();
        });
    });

    document.querySelectorAll(".delete-category").forEach(button => {
        button.addEventListener("click", () => {
            if (deleteCategoryName) {
                deleteCategoryName.textContent =
                    button.dataset.categoryName || "";
            }

            openModal(deleteCategoryModal);
        });
    });

    if (categorySearchInput) {
        categorySearchInput.addEventListener("input", () => {
            const search = categorySearchInput.value.toLowerCase().trim();
            let visibleCount = 0;

            categoryRows.forEach(row => {
                const matches = (row.dataset.search || "").includes(search);

                row.hidden = !matches;

                if (matches) {
                    visibleCount += 1;
                }
            });

            if (categorySearchEmpty) {
                categorySearchEmpty.hidden =
                    visibleCount !== 0 || search === "";
            }
        });
    }

    bindPreviewOnlyForm(
        document.getElementById("edit-category-form"),
        "Category editing is waiting for the backend endpoint. No changes were saved."
    );

    bindPreviewOnlyForm(
        document.getElementById("delete-category-form"),
        "Category deletion is waiting for the backend endpoint. No changes were made."
    );

    // PRODUCT MANAGEMENT

    const openAddProductButton = document.getElementById("open-add-product");

    const addProductModal = document.getElementById("add-product-modal");
    const editProductModal = document.getElementById("edit-product-modal");
    const deleteProductModal = document.getElementById("delete-product-modal");

    const productSearchInput = document.getElementById("product-search");
    const productCategoryFilter = document.getElementById("product-category-filter");
    const productStockFilter = document.getElementById("product-stock-filter");
    const productSortSelect = document.getElementById("product-sort");

    const resetProductFiltersButton =
        document.getElementById("reset-product-filters");

    const productTableBody = document.getElementById("product-table-body");

    const productRows = Array.from(
        document.querySelectorAll(".product-row")
    );

    const productSearchEmpty =
        document.getElementById("product-search-empty");

    const addProductForm = document.getElementById("add-product-form");

    const addImageInput = document.getElementById("product-image");
    const addImagePreview = document.getElementById("product-image-preview");
    const addImagePlaceholder = document.getElementById("product-image-placeholder");

    const removeAddImageButton =
        document.getElementById("remove-product-image");

    const addImageDropzone =
        document.getElementById("product-image-dropzone");

    const editProductForm = document.getElementById("edit-product-form");

    const editImageInput = document.getElementById("edit-product-image");
    const editImagePreview =
        document.getElementById("edit-product-image-preview");

    const editImagePlaceholder =
        document.getElementById("edit-product-image-placeholder");

    const editImageDropzone =
        document.getElementById("edit-product-image-dropzone");

    const deleteProductName =
        document.getElementById("delete-product-name");
    
    const deleteProductId =
        document.getElementById("delete-product-id");

    let addImageObjectUrl = null;
    let editImageObjectUrl = null;

    if (openAddProductButton) {
        openAddProductButton.addEventListener("click", () => {
            openModal(addProductModal);
        });
    }

    // ADD PRODUCT IMAGE PREVIEW

    if (addImageInput) {
        addImageInput.addEventListener("change", () => {
            const file = addImageInput.files?.[0] || null;

            if (file && !validateImageFile(file)) {
                addImageInput.value = "";

                addImageObjectUrl = previewLocalImage(
                    null,
                    addImagePreview,
                    addImagePlaceholder,
                    addImageObjectUrl
                );

                if (removeAddImageButton) {
                    removeAddImageButton.hidden = true;
                }

                return;
            }

            addImageObjectUrl = previewLocalImage(
                file,
                addImagePreview,
                addImagePlaceholder,
                addImageObjectUrl
            );

            if (removeAddImageButton) {
                removeAddImageButton.hidden = !file;
            }
        });
    }

    if (removeAddImageButton) {
        removeAddImageButton.addEventListener("click", () => {
            if (addImageInput) {
                addImageInput.value = "";
            }

            addImageObjectUrl = previewLocalImage(
                null,
                addImagePreview,
                addImagePlaceholder,
                addImageObjectUrl
            );

            removeAddImageButton.hidden = true;
        });
    }

    // ADD PRODUCT DRAG AND DROP

    bindDropzone(addImageDropzone, addImageInput);

    // EDIT PRODUCT MODAL

    document.querySelectorAll(".edit-product").forEach(button => {
        button.addEventListener("click", () => {
            const nameInput =
                document.getElementById("edit-product-name");

            const priceInput =
                document.getElementById("edit-product-price");

            const stockInput =
                document.getElementById("edit-product-stock");

            const categoryInput =
                document.getElementById("edit-product-category");

            if (nameInput) {
                nameInput.value = button.dataset.name || "";
            }

            if (priceInput) {
                priceInput.value = button.dataset.price || "";
            }

            if (stockInput) {
                stockInput.value = button.dataset.stock || "0";
            }

            if (categoryInput) {
                categoryInput.value = button.dataset.category || "";
            }

            if (editImageInput) {
                editImageInput.value = "";
            }

            editImageObjectUrl = previewLocalImage(
                null,
                editImagePreview,
                editImagePlaceholder,
                editImageObjectUrl
            );

            showStoredImage(
                button.dataset.image || "",
                editImagePreview,
                editImagePlaceholder
            );

            openModal(editProductModal);
        });
    });

    // EDIT PRODUCT IMAGE PREVIEW

    if (editImageInput) {
        editImageInput.addEventListener("change", () => {
            const file = editImageInput.files?.[0] || null;

            if (file && !validateImageFile(file)) {
                editImageInput.value = "";
                return;
            }

            editImageObjectUrl = previewLocalImage(
                file,
                editImagePreview,
                editImagePlaceholder,
                editImageObjectUrl
            );
        });
    }

    // EDIT PRODUCT DRAG AND DROP

    bindDropzone(editImageDropzone, editImageInput);

    // DELETE PRODUCT MODAL

    document.querySelectorAll(".delete-product").forEach(button => {
    button.addEventListener("click", () => {

        if (deleteProductName) {
            deleteProductName.textContent =
                button.dataset.name || "";
        }

        if (deleteProductId) {
            deleteProductId.value =
                button.dataset.id || "";
        }

        openModal(deleteProductModal);
    });
});

    // PRODUCT SEARCH AND FILTERING

    function filterProducts() {
        const search =
            productSearchInput?.value.toLowerCase().trim() || "";

        const selectedCategory =
            productCategoryFilter?.value || "";

        const selectedStock =
            productStockFilter?.value || "";

        let visibleCount = 0;

        productRows.forEach(row => {
            const name = row.dataset.name || "";
            const categoryName = row.dataset.categoryName || "";
            const categoryId = row.dataset.category || "";
            const stockQuantity = Number(row.dataset.stock || 0);

            const matchesSearch =
                name.includes(search) ||
                categoryName.includes(search);

            const matchesCategory =
                !selectedCategory ||
                categoryId === selectedCategory;

            const matchesStock =
                !selectedStock ||
                (selectedStock === "in-stock" && stockQuantity > 0) ||
                (selectedStock === "out-of-stock" && stockQuantity === 0);

            const visible =
                matchesSearch &&
                matchesCategory &&
                matchesStock;

            row.hidden = !visible;

            if (visible) {
                visibleCount += 1;
            }
        });

        if (productSearchEmpty) {
            productSearchEmpty.hidden =
                visibleCount !== 0 || productRows.length === 0;
        }
    }

    // PRODUCT SORTING

    function sortProducts() {
        if (!productTableBody || !productSortSelect) {
            return;
        }

        const sortedRows = [...productRows];

        switch (productSortSelect.value) {
            case "name":
                sortedRows.sort((a, b) =>
                    (a.dataset.name || "").localeCompare(
                        b.dataset.name || ""
                    )
                );
                break;

            case "price-low":
                sortedRows.sort((a, b) =>
                    Number(a.dataset.price) - Number(b.dataset.price)
                );
                break;

            case "price-high":
                sortedRows.sort((a, b) =>
                    Number(b.dataset.price) - Number(a.dataset.price)
                );
                break;

            case "stock-low":
                sortedRows.sort((a, b) =>
                    Number(a.dataset.stock) - Number(b.dataset.stock)
                );
                break;

            default:
                sortedRows.sort((a, b) =>
                    Number(a.dataset.id) - Number(b.dataset.id)
                );
        }

        sortedRows.forEach(row => {
            productTableBody.appendChild(row);
        });

        filterProducts();
    }

    if (productSearchInput) {
        productSearchInput.addEventListener("input", filterProducts);
    }

    if (productCategoryFilter) {
        productCategoryFilter.addEventListener("change", filterProducts);
    }

    if (productStockFilter) {
        productStockFilter.addEventListener("change", filterProducts);
    }

    if (productSortSelect) {
        productSortSelect.addEventListener("change", sortProducts);
    }

    // RESET PRODUCT FILTERS

    if (resetProductFiltersButton) {
        resetProductFiltersButton.addEventListener("click", () => {
            if (productSearchInput) {
                productSearchInput.value = "";
            }

            if (productCategoryFilter) {
                productCategoryFilter.value = "";
            }

            if (productStockFilter) {
                productStockFilter.value = "";
            }

            if (productSortSelect) {
                productSortSelect.value = "default";
            }

            sortProducts();
        });
    }

    // BACKEND CONNECTION PLACEHOLDERS

    bindPreviewOnlyForm(
        editProductForm,
        "Product editing is waiting for the backend endpoint. No changes were saved."
    );

    // RESET ADD PRODUCT FORM WHEN MODAL CLOSES

    if (addProductModal && addProductForm) {
        addProductModal.addEventListener("close", () => {
            addProductForm.reset();

            addImageObjectUrl = previewLocalImage(
                null,
                addImagePreview,
                addImagePlaceholder,
                addImageObjectUrl
            );

            if (removeAddImageButton) {
                removeAddImageButton.hidden = true;
            }
        });
    }

    // RESET EDIT PRODUCT FORM WHEN MODAL CLOSES

    if (editProductModal && editProductForm) {
        editProductModal.addEventListener("close", () => {
            editProductForm.reset();

            editImageObjectUrl = previewLocalImage(
                null,
                editImagePreview,
                editImagePlaceholder,
                editImageObjectUrl
            );
        });
    }

    // INITIAL PRODUCT FILTER

    filterProducts();

});


// MOBILE SIDEBAR FUNCTIONALITY

const sidebarToggle = document.getElementById("sidebar-toggle");
const adminSidebar = document.getElementById("admin-sidebar");
const sidebarOverlay = document.getElementById("sidebar-overlay");

if (sidebarToggle && adminSidebar && sidebarOverlay) {

    function openSidebar() {
        adminSidebar.classList.add("is-open");
        sidebarOverlay.classList.add("is-visible");

        sidebarToggle.setAttribute("aria-expanded", "true");
        sidebarToggle.setAttribute("aria-label", "Close navigation menu");

        document.body.classList.add("sidebar-open");
    }

    function closeSidebar() {
        adminSidebar.classList.remove("is-open");
        sidebarOverlay.classList.remove("is-visible");

        sidebarToggle.setAttribute("aria-expanded", "false");
        sidebarToggle.setAttribute("aria-label", "Open navigation menu");

        document.body.classList.remove("sidebar-open");
    }

    sidebarToggle.addEventListener("click", () => {

        const isOpen = adminSidebar.classList.contains("is-open");

        if (isOpen) {
            closeSidebar();
        } else {
            openSidebar();
        }

    });

    sidebarOverlay.addEventListener("click", closeSidebar);

    adminSidebar.querySelectorAll(".admin-nav a").forEach(link => {
        link.addEventListener("click", closeSidebar);
    });

    document.addEventListener("keydown", event => {

        if (event.key === "Escape") {
            closeSidebar();
        }

    });

    window.addEventListener("resize", () => {

        if (window.innerWidth > 768) {
            closeSidebar();
        }

    });

}

document.addEventListener("DOMContentLoaded", () => {

    document.querySelectorAll("[data-open-order]").forEach(button => {

        button.addEventListener("click", () => {

            const modal = document.getElementById(
                "order-info-" + button.dataset.openOrder
            );

            if (modal && !modal.open) {

                modal.showModal();

            }

        });

    });

    const selectedModal = document.querySelector(
        ".order-info-modal[data-auto-open]"
    );

    if (selectedModal && !selectedModal.open) {

        selectedModal.showModal();

    }

});

