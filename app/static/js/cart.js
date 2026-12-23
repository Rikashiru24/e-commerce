const quantitySelector = '.basket-edit input[name="quantity"]';
let savingQuantity = false;
let quantityTimer;

async function saveQuantity(quantity) {
    clearTimeout(quantityTimer);
    if (savingQuantity || quantity.value === quantity.defaultValue) return;

    const cart = quantity.closest(".basket-page");
    const error = cart.querySelector("[data-cart-error]");
    if (!quantity.validity.valid) {
        error.textContent = quantity.validationMessage;
        error.hidden = false;
        quantity.value = quantity.defaultValue;
        return;
    }

    const form = quantity.form;
    const data = new FormData(form);
    data.set("action", "update");

    savingQuantity = true;
    error.hidden = true;
    cart.setAttribute("aria-busy", "true");
    const quantities = cart.querySelectorAll(quantitySelector);
    const buttons = cart.querySelectorAll('button[type="submit"]:enabled');
    quantities.forEach(input => { input.readOnly = true; });
    buttons.forEach(button => { button.disabled = true; });

    try {
        // The buttons named "action" shadow the form's action property.
        const response = await fetch(form.getAttribute("action"), { method: "POST", body: data });
        if (!response.ok) throw new Error("Cart update failed");

        const page = new DOMParser().parseFromString(await response.text(), "text/html");
        const updatedCart = page.querySelector(".basket-page");
        if (!updatedCart) {
            if (!response.redirected) throw new Error("Cart response is missing");
            window.location.assign(response.url);
            return;
        }

        const selectedAddress = cart.querySelector('input[name="address_id"]:checked');
        for (const address of updatedCart.querySelectorAll('input[name="address_id"]')) {
            if (address.value === selectedAddress?.value) address.checked = true;
        }

        const activeQuantity = document.activeElement?.matches(quantitySelector)
            ? document.activeElement.id
            : null;
        cart.replaceWith(updatedCart);
        if (activeQuantity) document.getElementById(activeQuantity)?.focus({ preventScroll: true });
    } catch {
        quantity.value = quantity.defaultValue;
        error.textContent = "Could not confirm the quantity change. Try again.";
        error.hidden = false;
    } finally {
        savingQuantity = false;
        cart.removeAttribute("aria-busy");
        quantities.forEach(input => { input.readOnly = false; });
        buttons.forEach(button => { button.disabled = false; });
    }
}

document.addEventListener("input", event => {
    const quantity = event.target;
    if (!quantity.matches(quantitySelector)) return;

    clearTimeout(quantityTimer);
    if (quantity.validity.valid) {
        quantityTimer = setTimeout(() => saveQuantity(quantity), 350);
    }
});

document.addEventListener("change", event => {
    if (event.target.matches(quantitySelector)) saveQuantity(event.target);
});

document.addEventListener("submit", event => {
    if (!event.target.closest(".basket-page")) return;

    if (savingQuantity) {
        event.preventDefault();
    } else if (event.submitter?.value === "update") {
        event.preventDefault();
        saveQuantity(event.target.elements.quantity);
    }
});
