const form = document.querySelector("form");

form.addEventListener("submit", async function (event) {
    event.preventDefault();

    const consent = confirm(
        "This is an educational simulation. Only your demo alias and test completion status will be recorded. Continue?"
    );

    if (!consent) return;

    const username = document.querySelector("#username").value.trim();

    try {
        const response = await fetch("/submit", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                demo_username: username,
                consent: true,
                completed: true
            })
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.message || "Unable to submit.");
            return;
        }

        alert("Awareness test recorded successfully!");
        form.reset();

    } catch (error) {
        alert("Server connection failed. Please try again.");
    }
});
