document.addEventListener("DOMContentLoaded", () => {
    const launcher = document.createElement("button");
    launcher.id = "tavor-chat-launcher";
    launcher.type = "button";
    launcher.setAttribute("aria-label", "Open customer support chat");
    launcher.textContent = "✉";

    const chat = document.createElement("section");
    chat.id = "tavor-chat-window";
    chat.setAttribute("aria-label", "Tavor Trail Gear support chat");

    chat.innerHTML = `
        <header class="tavor-chat-header">
            <div class="tavor-chat-brand">
                <div class="tavor-chat-avatar">✦</div>
                <div>
                    <div class="tavor-chat-title">Tavor Trail Gear</div>
                    <div class="tavor-chat-status">● AI Customer Support</div>
                </div>
            </div>
            <button id="tavor-chat-close" type="button"
                    aria-label="Close chat">&times;</button>
        </header>

        <div class="tavor-chat-welcome">
            Hello! Welcome to Tavor Trail Gear.
            Ask me about shipping, returns, warranty, rentals, and more.
            You can write in English or Hebrew.
        </div>

        <div id="tavor-chat-messages" aria-live="polite">
            <div class="tavor-message bot">
                How can I help you today?
            </div>
        </div>

        <form class="tavor-chat-input-area" id="tavor-chat-form">
            <input
                id="tavor-chat-input"
                type="text"
                placeholder="Type your question..."
                autocomplete="off"
                required
            >
            <button id="tavor-chat-send" type="submit"
                    aria-label="Send message">➤</button>
        </form>
    `;

    document.body.appendChild(launcher);
    document.body.appendChild(chat);

    const closeButton = document.getElementById("tavor-chat-close");
    const form = document.getElementById("tavor-chat-form");
    const input = document.getElementById("tavor-chat-input");
    const messages = document.getElementById("tavor-chat-messages");
    const sendButton = document.getElementById("tavor-chat-send");

    launcher.addEventListener("click", () => {
        chat.classList.toggle("open");

        if (chat.classList.contains("open")) {
            input.focus();
        }
    });

    closeButton.addEventListener("click", () => {
        chat.classList.remove("open");
    });

    function addMessage(text, sender, sources = []) {
        const message = document.createElement("div");
        message.className = `tavor-message ${sender}`;
        message.textContent = text;

        // Support right-to-left Hebrew messages.
        message.dir = /[\u0590-\u05FF]/.test(text) ? "rtl" : "auto";

        if (sources.length > 0) {
            const sourceBox = document.createElement("div");
            sourceBox.className = "tavor-sources";

            const heading = document.createElement("strong");
            heading.textContent = "Sources";
            sourceBox.appendChild(heading);

            sources.forEach(source => {
                const item = document.createElement("div");
                item.textContent = source.document;
                sourceBox.appendChild(item);
            });

            message.appendChild(sourceBox);
        }

        messages.appendChild(message);
        messages.scrollTop = messages.scrollHeight;
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        const question = input.value.trim();

        if (!question) return;

        addMessage(question, "user");
        input.value = "";
        input.disabled = true;
        sendButton.disabled = true;

        const loading = document.createElement("div");
        loading.className = "tavor-message bot";
        loading.textContent = "Thinking...";
        messages.appendChild(loading);
        messages.scrollTop = messages.scrollHeight;

        try {
            const response = await fetch("/ask", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ question })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Something went wrong.");
            }

            loading.remove();

            addMessage(
                data.answer,
                "bot",
                data.sources || []
            );

        } catch (error) {
            loading.remove();

            addMessage(
                "Sorry, I couldn't connect to the support service. " +
                "Please try again. (" + error.message + ")",
                "bot"
            );

        } finally {
            input.disabled = false;
            sendButton.disabled = false;
            input.focus();
        }
    });
});