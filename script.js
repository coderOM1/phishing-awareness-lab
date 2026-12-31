
const form = document.getElementById("loginForm");
const message = document.getElementById("message");

form.addEventListener("submit", async function(event) {

    event.preventDefault();

    const username = document
        .getElementById("username")
        .value.trim();

    if (!username) {
        message.textContent = "Please enter a demo username.";
        return;
    }

    const consent = confirm(
        "This is an educational awareness test. " +
        "Your demo username and completion status " +
        "will be recorded anonymously. Continue?"
    );

    if (!consent) {
        message.textContent = "Submission cancelled.";
        return;
    }

    const responseData = {
        demo_username: username,
        consent: true,
        completed: true
    };

    try {

        const response = await fetch("/submit", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(responseData)

        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Submission failed");
        }

        message.textContent =
            "Awareness test submitted successfully!";

        form.reset();

    } catch (error) {

        message.textContent =
            "Could not submit. Please check the server.";

        console.error(error);

    }

});
