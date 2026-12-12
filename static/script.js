const editor = document.querySelector("#program");
const output = document.querySelector("#output");
const runButton = document.querySelector("#run-button");

runButton.addEventListener("click", async () => {
  output.textContent = "Sending...";

    try {
        const response = await fetch("/api/receive", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ source: editor.value }),
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail ?? `Server returned ${response.status}`);
        }

        const result = await response.json();
        output.textContent = result.output.join("\n");
    
    } catch (error) {
        output.textContent = `Request failed: ${error.message}`;
    }
});