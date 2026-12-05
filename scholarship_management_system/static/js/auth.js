
document.addEventListener("DOMContentLoaded", function () {

    // ========================================
    // SHOW / HIDE PASSWORD
    // ========================================

    const toggleButtons = document.querySelectorAll(
        "[data-password-target]"
    );

    toggleButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            const targetId = button.dataset.passwordTarget;

            const input = document.getElementById(targetId);

            const icon = button.querySelector("i");

            if (!input) return;

            const isHidden = input.type === "password";

            input.type = isHidden ? "text" : "password";

            if (icon) {

                icon.className = isHidden
                    ? "bi bi-eye-slash"
                    : "bi bi-eye";

            }

            const fieldName = targetId === "confirm_password"
                ? "confirm password"
                : "password";

            button.setAttribute(
                "aria-label",
                (isHidden ? "Hide " : "Show ") + fieldName
            );

            button.setAttribute(
                "aria-pressed",
                String(isHidden)
            );

        });

    });


    // ========================================
    // PASSWORD MATCH VALIDATION
    // ========================================

    const password = document.getElementById("password");

    const confirmPassword = document.getElementById(
        "confirm_password"
    );

    const matchMessage = document.getElementById(
        "passwordMatch"
    );

    if (password && confirmPassword && matchMessage) {

        function validatePasswordMatch() {

            if (confirmPassword.value === "") {

                matchMessage.textContent = "";

                matchMessage.className = "form-text";

                confirmPassword.setCustomValidity("");

                return;

            }

            if (password.value === confirmPassword.value) {

                matchMessage.textContent =
                    "Passwords match.";

                matchMessage.className =
                    "form-text text-success";

                confirmPassword.setCustomValidity("");

            } else {

                matchMessage.textContent =
                    "Passwords do not match.";

                matchMessage.className =
                    "form-text text-danger";

                confirmPassword.setCustomValidity(
                    "Passwords do not match."
                );

            }

        }

        password.addEventListener(
            "input",
            validatePasswordMatch
        );

        confirmPassword.addEventListener(
            "input",
            validatePasswordMatch
        );

        validatePasswordMatch();

    }


    // ========================================
    // QUICK DEMO ACCESS
    // ========================================

    const demoAccounts = {

    admin: {
        email: "demo.admin01@example.test",
        password: "DemoPass123!",
        label: "Sample Coordinator"
    },

    committee: {
        email: "demo.committee01@example.test",
        password: "DemoPass123!",
        label: "Sample Committee Member"
    },

    applicant: {
        email: "demo.applicant01@example.test",
        password: "DemoPass123!",
        label: "Sample Applicant"
    }

};


    const demoButtons = document.querySelectorAll(
        "[data-demo-role]"
    );

    const emailInput = document.getElementById("email");

    const passwordInput = document.getElementById("password");

    const demoStatus = document.getElementById("demoStatus");


    // Clear selected account
    function clearDemoSelection() {

        demoButtons.forEach(function (button) {

            button.classList.remove("selected");

            button.setAttribute(
                "aria-pressed",
                "false"
            );

        });

        if (demoStatus) {

            demoStatus.textContent = "";

            demoStatus.classList.remove("visible");

        }

    }


    // Fill sample account credentials
    demoButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            const role = button.dataset.demoRole;

            const account = demoAccounts[role];

            if (!account || !emailInput || !passwordInput) {

                return;

            }

            clearDemoSelection();

            emailInput.value = account.email;

            passwordInput.value = account.password;


            // Highlight selected sample account
            button.classList.add("selected");

            button.setAttribute(
                "aria-pressed",
                "true"
            );


            // Display confirmation
            if (demoStatus) {

                demoStatus.textContent =
                    account.label +
                    " selected. Click Sign In to continue.";

                demoStatus.classList.add("visible");

            }


            // Focus Sign In button
            const submitButton = document.querySelector(
                ".auth-submit"
            );

            if (submitButton) {

                submitButton.focus();

            }

        });

    });


    // Remove selection when credentials are manually edited
    if (demoButtons.length > 0) {

        if (emailInput) {

            emailInput.addEventListener(
                "input",
                clearDemoSelection
            );

        }

        if (passwordInput) {

            passwordInput.addEventListener(
                "input",
                clearDemoSelection
            );

        }

    }

});
