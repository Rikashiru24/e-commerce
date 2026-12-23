const partialMobilePattern = /^9[0-9]{0,9}$/;
const formattedMobilePattern = /^\+63(9[0-9]{9})$/;

document.querySelectorAll("[data-ph-mobile]").forEach(input => {
    const help = document.getElementById(`${input.id}-help`);
    const helpText = help.textContent;
    let lastAcceptedValue = input.defaultValue;

    input.addEventListener("input", () => {
        const formattedNumber = input.value.match(formattedMobilePattern);
        const digits = formattedNumber ? formattedNumber[1] : input.value;

        if (digits === "" || partialMobilePattern.test(digits)) {
            lastAcceptedValue = digits;
            if (formattedNumber) {
                input.value = digits;
            }
            help.textContent = helpText;
        } else {
            input.value = lastAcceptedValue;
            help.textContent = "Use digits only, start with 9, and enter at most 10 digits.";
        }
    });
});
