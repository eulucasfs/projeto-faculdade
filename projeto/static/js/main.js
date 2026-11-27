document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".alert").forEach((alert) => {
        window.setTimeout(() => {
            alert.style.opacity = "0";
            window.setTimeout(() => alert.remove(), 250);
        }, 5000);
    });

    document.querySelectorAll("form").forEach((form) => {
        form.addEventListener("submit", () => {
            const submit = form.querySelector("button[type='submit']");
            if (submit) submit.setAttribute("disabled", "disabled");
        });
    });
});
