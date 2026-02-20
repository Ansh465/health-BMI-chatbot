document.addEventListener('DOMContentLoaded', function () {
    const chatInput = document.querySelector('.chat-input-area input');
    const sendBtn = document.querySelector('.chat-input-area button');
    const chatWindow = document.querySelector('.chat-window');

    if (sendBtn && chatInput) {
        sendBtn.addEventListener('click', sendMessage);
        chatInput.addEventListener('keypress', function (e) {
            if (e.key === 'Enter') sendMessage();
        });
    }

    function sendMessage() {
        const text = chatInput.value;
        if (text.trim() === '') return;

        // Add user message
        addMessage('user', text);
        chatInput.value = '';

        // Show typing indicator
        const typingId = addMessage('bot', 'Typing...');

        fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message: text })
        })
            .then(response => response.json())
            .then(data => {
                // Remove typing indicator
                const typingMsg = document.getElementById(typingId);
                if (typingMsg) typingMsg.remove();

                addMessage('bot', data.response);
            })
            .catch(error => {
                console.error('Error:', error);
                const typingMsg = document.getElementById(typingId);
                if (typingMsg) typingMsg.remove();
                addMessage('bot', "Sorry, I couldn't reach the server.");
            });
    }

    // BMI Count-up Animation
    const bmiValueEl = document.querySelector('.bmi-value');
    if (bmiValueEl) {
        const targetBmi = parseFloat(bmiValueEl.textContent);
        if (!isNaN(targetBmi)) {
            let currentBmi = 0;
            const duration = 1500; // ms
            const frameDuration = 1000 / 60;
            const totalFrames = Math.round(duration / frameDuration);
            const increment = targetBmi / totalFrames;
            let frame = 0;

            const counter = setInterval(() => {
                frame++;
                currentBmi += increment;
                if (frame >= totalFrames) {
                    bmiValueEl.textContent = targetBmi.toFixed(1);
                    clearInterval(counter);
                } else {
                    bmiValueEl.textContent = currentBmi.toFixed(1);
                }
            }, frameDuration);
        }
    }

    function addMessage(sender, text) {
        const msgDiv = document.createElement('div');
        msgDiv.classList.add('message', sender);

        // Add icons based on sender
        const iconName = sender === 'bot' ? 'bot' : 'user';
        msgDiv.innerHTML = `<i data-lucide="${iconName}" style="width: 14px; height: 14px; margin-right: 8px; vertical-align: middle; opacity: 0.7;"></i> ${text}`;

        // Generate a unique ID for typing indicators
        if (text === 'Typing...') {
            const id = 'typing-' + Date.now();
            msgDiv.id = id;
            chatWindow.appendChild(msgDiv);
            scrollToBottom();
            lucide.createIcons({ attrs: { 'data-lucide': iconName }, root: msgDiv });
            return id;
        }

        chatWindow.appendChild(msgDiv);
        lucide.createIcons({ attrs: { 'data-lucide': iconName }, root: msgDiv });
        scrollToBottom();
    }

    function scrollToBottom() {
        chatWindow.scrollTo({
            top: chatWindow.scrollHeight,
            behavior: 'smooth'
        });
    }
});
