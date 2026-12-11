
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

const loginform = document.getElementById("login-form")

const loginError = document.getElementById("login-error");

if (loginform) {
    loginform.addEventListener("submit", async (event) => {
        event.preventDefault();
        const formData = new FormData(loginform);

        loginError.hidden = true; 
        loginError.textContent = ""; 

    try {
        const response = await fetch(loginform.action, {
            method: "POST",
            body: formData
    });

    const data = await response.json();

    if (!response.ok) {
        loginError.textContent = data.message || "Login failed. Please try again.";
        loginError.hidden = false;
        return;
    }

    sessionStorage.setItem("authToken", data.access_token);

    window.location.href = "/shop/";
 
  } catch (error) {
    console.error("Login Error:", error);
    }
    
});
}


