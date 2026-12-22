
document.querySelectorAll(".password-toggle").forEach(button => {
    button.addEventListener("click", () => {
        const input = button.parentElement.querySelector("input");
        const isVisible = input.type === "text";

        input.type = isVisible ? "password" : "text";

        button.setAttribute("aria-pressed", String(!isVisible));

        button.setAttribute(
            "aria-label",
            isVisible ? "Show password" : "Hide password"
        );
    });
});

const password = document.getElementById("password");
const confirmPassword = document.getElementById("confirm_password");
const passwordError = document.getElementById("password-error");

if (password && confirmPassword && passwordError) {
    function validatePasswords() {
        const matches = password.value === confirmPassword.value;

        confirmPassword.setCustomValidity(
            matches ? "" : "Passwords do not match."
        );

        passwordError.hidden =
            matches || confirmPassword.value === "";

        confirmPassword.classList.toggle(
            "invalid",
            !matches && confirmPassword.value !== ""
        );
    }

    password.addEventListener("input", validatePasswords);
    confirmPassword.addEventListener("input", validatePasswords);

    validatePasswords();
}

const phoneInput = document.getElementById("phone");
const phoneHelp = document.getElementById("phone-help");

if (phoneInput && phoneHelp) {
    const partialMobilePattern = /^9[0-9]{0,9}$/;
    const helpText = phoneHelp.textContent.trim();
    let lastAcceptedValue = "";

    phoneInput.addEventListener("input", () => {
        const value = phoneInput.value;

        if (value === "" || partialMobilePattern.test(value)) {
            lastAcceptedValue = value;
            phoneHelp.textContent = helpText;
            return;
        }

        phoneInput.value = lastAcceptedValue;
        phoneHelp.textContent =
            "Use digits only, start with 9, and enter at most 10 digits.";
    });
}




