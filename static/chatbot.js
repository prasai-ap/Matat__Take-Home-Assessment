
document.addEventListener("DOMContentLoaded", () => {
    // Chat launcher button
    const launcher = document.createElement("button");
    launcher.id = "tavor-chat-launcher";
    launcher.type = "button";
    launcher.setAttribute("aria-label", "Open customer support chat");

    launcher.innerHTML = `
        <svg viewBox="0 0 24 24" width="26" height="26"
             fill="none" stroke="currentColor" stroke-width="1.8"
             stroke-linecap="round" stroke-linejoin="round"
             aria-hidden="true">
            <path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5
                     8.4 8.4 0 0 1-4-.99L3 21l1.99-5.5
                     A8.4 8.4 0 0 1 4 11.5
                     8.5 8.5 0 0 1 12.5 3h.5
                     a8.5 8.5 0 0 1 8 8.5Z"/>
        </svg>
    `;

    // Chat window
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

        <!-- Welcome greeting -->
        <div class="tavor-chat-welcome" id="tavor-chat-welcome">
            <div id="tavor-welcome-text">
                Hello! Welcome to Tavor Trail Gear.
                Ask me about shipping, returns, warranty, rentals, and more.
                You can write in English or Hebrew.
            </div>

            <button id="tavor-translate" type="button">
                Translate to Hebrew
            </button>
        </div>

        <!-- Chat messages -->
        <div id="tavor-chat-messages" aria-live="polite">
            <div class="tavor-message bot" id="tavor-initial-message">
                How can I help you today?
            </div>
        </div>

        <!-- Suggested questions: above the input -->
        <div class="tavor-suggestions" id="tavor-suggestions">
            <div id="tavor-suggestions-title"
                 class="tavor-suggestions-title">
                Suggested questions
            </div>

            <div id="tavor-suggestion-list"></div>
        </div>

        <!-- User input -->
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

    // DOM references
    const closeButton = document.getElementById("tavor-chat-close");
    const form = document.getElementById("tavor-chat-form");
    const input = document.getElementById("tavor-chat-input");
    const messages = document.getElementById("tavor-chat-messages");
    const sendButton = document.getElementById("tavor-chat-send");

    const welcomeText = document.getElementById("tavor-welcome-text");
    const translateButton = document.getElementById("tavor-translate");
    const welcomeContainer = document.getElementById("tavor-chat-welcome");

    const suggestionsTitle = document.getElementById(
        "tavor-suggestions-title"
    );

    const suggestionList = document.getElementById(
        "tavor-suggestion-list"
    );

    const suggestionsContainer = document.getElementById(
        "tavor-suggestions"
    );

    // Chat state
    let currentLanguage = "en";
    let isLoading = false;
    let hasStartedChat = false;

    // English and Hebrew translations
    const translations = {
        en: {
            greeting:
                "Hello! Welcome to Tavor Trail Gear. Ask me about shipping, returns, warranty, rentals, and more. You can write in English or Hebrew.",

            translate: "Translate to Hebrew",
            suggestions: "Suggested questions",
            placeholder: "Type your question...",
            initialMessage: "How can I help you today?",
            thinking: "Thinking...",

            questions: [
                "What are your shipping options?",
                "What is your return policy?",
                "What does your warranty cover?",
                "Do you offer equipment rentals?"
            ]
        },

        he: {
            greeting:
                "שלום! ברוכים הבאים ל-Tavor Trail Gear. אפשר לשאול אותי על משלוחים, החזרות, אחריות, השכרות ועוד. אפשר לכתוב בעברית או באנגלית.",

            translate: "Translate to English",
            suggestions: "שאלות מומלצות",
            placeholder: "כתבו את השאלה שלכם...",
            initialMessage: "איך אוכל לעזור לכם היום?",
            thinking: "חושב...",

            questions: [
                "מהן אפשרויות המשלוח שלכם?",
                "מהי מדיניות ההחזרות שלכם?",
                "מה כוללת האחריות שלכם?",
                "האם אתם מציעים השכרת ציוד?"
            ]
        }
    };

    // Detect Hebrew text
    function isHebrew(text) {
        return /[\u0590-\u05FF]/.test(text);
    }

    // Render suggested questions
    function renderSuggestions() {
        const language = translations[currentLanguage];

        suggestionsTitle.textContent = language.suggestions;
        suggestionsTitle.dir = currentLanguage === "he" ? "rtl" : "ltr";

        suggestionList.innerHTML = "";

        language.questions.forEach((question) => {
            const button = document.createElement("button");

            button.type = "button";
            button.className = "tavor-suggestion";
            button.textContent = question;
            button.dir = currentLanguage === "he" ? "rtl" : "ltr";

            button.addEventListener("click", () => {
                sendQuestion(question);
            });

            suggestionList.appendChild(button);
        });
    }

    // Update greeting and language
    function updateGreeting() {
        const language = translations[currentLanguage];

        welcomeText.textContent = language.greeting;
        welcomeText.dir = currentLanguage === "he" ? "rtl" : "ltr";

        welcomeContainer.dir = currentLanguage === "he" ? "rtl" : "ltr";

        translateButton.textContent = language.translate;
        input.placeholder = language.placeholder;

        // Translate the initial chatbot message
        const initialMessage = document.getElementById(
            "tavor-initial-message"
        );

        if (initialMessage) {
            initialMessage.textContent = language.initialMessage;
            initialMessage.dir = currentLanguage === "he" ? "rtl" : "ltr";
        }

        // Show suggestions only before the conversation starts
        if (!hasStartedChat) {
            suggestionsContainer.style.display = "block";
            renderSuggestions();
        }
    }

    // Toggle between English and Hebrew
    translateButton.addEventListener("click", () => {
        currentLanguage = currentLanguage === "en" ? "he" : "en";

        updateGreeting();
    });

    // Open and close chat
    launcher.addEventListener("click", () => {
        chat.classList.toggle("open");

        if (chat.classList.contains("open")) {
            input.focus();
        }
    });

    closeButton.addEventListener("click", () => {
        chat.classList.remove("open");
    });

    // Display chat messages
    function addMessage(text, sender) {
        const message = document.createElement("div");

        message.className = `tavor-message ${sender}`;
        message.textContent = text;
        message.dir = isHebrew(text) ? "rtl" : "auto";

        messages.appendChild(message);
        messages.scrollTop = messages.scrollHeight;
    }

    // Submit a question to FastAPI
    async function sendQuestion(question) {
        if (!question || isLoading) return;

        isLoading = true;
        hasStartedChat = true;

        // Hide suggestions after the first question
        suggestionsContainer.style.display = "none";

        const questionIsHebrew = isHebrew(question);

        // Display user's question
        addMessage(question, "user");

        input.value = "";
        input.disabled = true;
        sendButton.disabled = true;

        // Disable suggestion buttons while processing
        const suggestionButtons =
            suggestionList.querySelectorAll("button");

        suggestionButtons.forEach((button) => {
            button.disabled = true;
        });

        // Language-aware thinking indicator
        const loading = document.createElement("div");

        loading.className = "tavor-message bot";
        loading.textContent = questionIsHebrew
            ? translations.he.thinking
            : translations.en.thinking;

        loading.dir = questionIsHebrew ? "rtl" : "ltr";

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
                throw new Error(
                    data.detail || "Something went wrong."
                );
            }

            loading.remove();

            // Display assistant response
            addMessage(data.answer, "bot");

        } catch (error) {
            loading.remove();

            const errorMessage = questionIsHebrew
                ? "מצטערים, לא הצלחנו להתחבר לשירות התמיכה. אנא נסו שוב."
                : "Sorry, I couldn't connect to the support service. Please try again.";

            addMessage(errorMessage, "bot");

        } finally {
            isLoading = false;

            input.disabled = false;
            sendButton.disabled = false;

            suggestionButtons.forEach((button) => {
                button.disabled = false;
            });

            input.focus();
        }
    }

    // Handle manually typed questions
    form.addEventListener("submit", (event) => {
        event.preventDefault();

        const question = input.value.trim();

        if (!question) return;

        sendQuestion(question);
    });

    // Initialize chatbot in English
    updateGreeting();
});
