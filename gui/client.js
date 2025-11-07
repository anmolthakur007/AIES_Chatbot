// client.js
const CHAT_URL = 'http://127.0.0.1:8000/chat';

// Helper function to append messages to the display
function appendMessage(text, sender) {
    const history = document.getElementById('chat-history');
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message', sender);
    messageDiv.innerText = text;
    history.appendChild(messageDiv);
    // Auto-scroll to the bottom
    history.scrollTop = history.scrollHeight;
}

// Main logic to communicate with the FastAPI backend
async function sendMessage() {
    const inputElement = document.getElementById('message-input');
    const message = inputElement.value.trim();
    
    if (!message) return; // Ignore empty messages

    // 1. Display the user message and clear the input
    appendMessage(message, 'user');
    inputElement.value = ''; 
    
    // Show a temporary "Bot is typing..." message (CRITICAL for latency)
    appendMessage("Bot is thinking...", 'bot_typing');

    const payload = { message: message };
    
    try {
        const response = await fetch(CHAT_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload)
        });

        // Remove the typing indicator immediately after the fetch completes
        const typingIndicator = document.querySelector('.bot_typing');
        if (typingIndicator) typingIndicator.remove();
        
        if (!response.ok) {
            throw new Error(`API returned status ${response.status}`);
        }

        const data = await response.json();
        
        // Use the reply_text from your ChatResponse model
        appendMessage(data.reply_text, 'bot');
        
    } catch (error) {
        console.error("Communication error:", error);
        
        // Remove typing indicator if it exists
        const typingIndicator = document.querySelector('.bot_typing');
        if (typingIndicator) typingIndicator.remove();
        
        appendMessage("An error occurred. Check the server console.", 'bot');
    }
}

// Add event listeners to the button and the input field (for Enter key)
document.getElementById('send-button').addEventListener('click', sendMessage);
document.getElementById('message-input').addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        sendMessage();
    }
});