const chatBox = document.getElementById('chat-box');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');

// Generate unique session ID for LangGraph memory
const sessionId = Math.random().toString(36).substring(2, 15);

function appendMessage(sender, text) {
    const div = document.createElement('div');
    div.classList.add('message');
    div.classList.add(sender === 'user' ? 'user-message' : 'ai-message');
    
    // Simple bolding formatter for markdown-like text
    const formattedText = text.replace(/\\*\\*(.*?)\\*\\*/g, '<strong>$1</strong>');
    div.innerHTML = `<p>${formattedText.replace(/\\n/g, '<br>')}</p>`;
    
    chatBox.appendChild(div);
    chatBox.scrollTop = chatBox.scrollHeight;
}

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text) return;

    appendMessage('user', text);
    userInput.value = '';
    sendBtn.disabled = true;

    // Optional: Add a typing indicator
    const typingDiv = document.createElement('div');
    typingDiv.classList.add('message', 'ai-message');
    typingDiv.innerHTML = '<p><em>Typing...</em></p>';
    typingDiv.id = 'typing-indicator';
    chatBox.appendChild(typingDiv);
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text, session_id: sessionId })
        });
        
        chatBox.removeChild(typingDiv);
        
        const data = await response.json();
        appendMessage('ai', data.response);
    } catch (err) {
        if(document.getElementById('typing-indicator')) {
            chatBox.removeChild(document.getElementById('typing-indicator'));
        }
        appendMessage('ai', "Sorry, I am having trouble connecting right now.");
    } finally {
        sendBtn.disabled = false;
        userInput.focus();
    }
}

sendBtn.addEventListener('click', sendMessage);
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        sendMessage();
    }
});
