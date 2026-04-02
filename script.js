/**
 * Switches language while staying on the same page
 * @param {string} lang - Target language code ('uz', 'ru', 'en')
 */
function switchLanguage(lang) {
    const currentPath = window.location.pathname;
    const currentPage = currentPath.split('/').pop();
    
    // Define page mappings for each language
    const pageMappings = {
        'index.html': { uz: 'index.html', ru: 'index-ru.html', en: 'index-eng.html' },
        'index-ru.html': { uz: 'index.html', ru: 'index-ru.html', en: 'index-eng.html' },
        'index-eng.html': { uz: 'index.html', ru: 'index-ru.html', en: 'index-eng.html' },
        'simptom.html': { uz: 'simptom.html', ru: 'simptom-ru.html', en: 'simptom-eng.html' },
        'simptom-ru.html': { uz: 'simptom.html', ru: 'simptom-ru.html', en: 'simptom-eng.html' },
        'simptom-eng.html': { uz: 'simptom.html', ru: 'simptom-ru.html', en: 'simptom-eng.html' },
        'ai.html': { uz: 'ai.html', ru: 'ai-ru.html', en: 'ai-eng.html' },
        'ai-ru.html': { uz: 'ai.html', ru: 'ai-ru.html', en: 'ai-eng.html' },
        'ai-eng.html': { uz: 'ai.html', ru: 'ai-ru.html', en: 'ai-eng.html' },
        'jamoa.html': { uz: 'jamoa.html', ru: 'jamoa-ru.html', en: 'jamoa-eng.html' },
        'jamoa-ru.html': { uz: 'jamoa.html', ru: 'jamoa-ru.html', en: 'jamoa-eng.html' },
        'jamoa-eng.html': { uz: 'jamoa.html', ru: 'jamoa-ru.html', en: 'jamoa-eng.html' },
        'login.html': { uz: 'login.html', ru: 'login-ru.html', en: 'login-eng.html' },
        'login-ru.html': { uz: 'login.html', ru: 'login-ru.html', en: 'login-eng.html' },
        'login-eng.html': { uz: 'login.html', ru: 'login-ru.html', en: 'login-eng.html' },
        'registr.html': { uz: 'registr.html', ru: 'regisrt-ru.html', en: 'registr-eng.html' },
        'regisrt-ru.html': { uz: 'registr.html', ru: 'regisrt-ru.html', en: 'registr-eng.html' },
        'registr-eng.html': { uz: 'registr.html', ru: 'regisrt-ru.html', en: 'registr-eng.html' }
    };
    
    const targetPage = pageMappings[currentPage]?.[lang];
    if (targetPage) {
        window.location.href = targetPage;
    }
}

const API_URL = 'http://localhost:8000';

/**
 * Converts markdown bold (**text**) to HTML <strong> tags
 * @param {string} text - Raw text with markdown
 * @returns {string} - HTML with bold tags
 */
function renderMarkdownBold(text) {
    if (!text) return '';
    return text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
}

/**
 * Gets localized chat UI texts based on current language
 */
function getChatUITexts() {
    const lang = detectLanguage();
    const texts = {
        'uz': {
            placeholder: 'Savolingizni yozing...',
            loading: 'Yuklanmoqda...',
            button: 'Yuborish',
            error: 'Kechirasiz, xatolik yuz berdi. Iltimos, keyinroq qayta urinib ko\'ring.',
            initialMessage: 'Salom, men MedAI yordamchisiman. Sizga qanday yordam bera olaman?'
        },
        'ru': {
            placeholder: 'Введите ваш вопрос...',
            loading: 'Загрузка...',
            button: 'Отправить',
            error: 'Извините, произошла ошибка. Пожалуйста, попробуйте позже.',
            initialMessage: 'Здравствуйте, я MedAI помощник. Чем могу помочь?'
        },
        'en': {
            placeholder: 'Type your question...',
            loading: 'Loading...',
            button: 'Send',
            error: 'Sorry, an error occurred. Please try again later.',
            initialMessage: 'Hello, I am MedAI assistant. How can I help you?'
        }
    };
    return texts[lang] || texts['en'];
}

/**
 * Updates chat UI texts based on current language
 */
function updateChatUITexts() {
    const texts = getChatUITexts();
    
    const chatInput = document.getElementById('chatInput');
    const sendButton = document.querySelector('.chat-actions .btn-primary');
    const initialMessage = document.querySelector('.chat-messages .message.bot');
    
    if (chatInput) chatInput.placeholder = texts.placeholder;
    if (sendButton) sendButton.textContent = texts.button;
    if (initialMessage && initialMessage.textContent.includes('MedAI')) {
        initialMessage.innerHTML = renderMarkdownBold(texts.initialMessage);
    }
}
function detectLanguage() {
    const path = window.location.pathname;
    if (path.includes('-ru')) return 'ru';
    if (path.includes('-eng')) return 'en';
    return 'uz';
}

/**
 * Sends symptom data to the backend for AI analysis
 */
async function checkSymptoms() {
    const symptomsInput = document.getElementById('symptoms');
    const ageInput = document.getElementById('ageInput');
    const durationInput = document.getElementById('durationInput');
    const genderInput = document.getElementById('genderInput');
    const resultBox = document.getElementById('resultBox');
    
    const symptoms = symptomsInput.value.trim();
    const age = ageInput ? parseInt(ageInput.value) : null;
    const duration = durationInput ? durationInput.value : '';
    const gender = genderInput ? genderInput.value : '';
    const language = detectLanguage();
    
    if (!symptoms) {
        const messages = {
            'uz': 'Iltimos, simptomlaringizni kiriting.',
            'ru': 'Пожалуйста, введите ваши симптомы.',
            'en': 'Please enter your symptoms.'
        };
        resultBox.textContent = messages[language] || messages['en'];
        return;
    }
    
    // Show loading message
    const loadingMessages = {
        'uz': 'Tahlil qilinmoqda...',
        'ru': 'Выполняется анализ...',
        'en': 'Analyzing...'
    };
    resultBox.textContent = loadingMessages[language] || loadingMessages['en'];
    
    try {
        const response = await fetch(`${API_URL}/check-symptoms`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                symptoms: symptoms,
                age: age || null,
                duration: duration || null,
                gender: gender || null,
                language: language
            })
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        resultBox.innerHTML = renderMarkdownBold(data.response);
        
    } catch (error) {
        console.error('Symptom check error:', error);
        const errorMessages = {
            'uz': 'Kechirasiz, tahlil vaqtida xatolik yuz berdi. Iltimos, keyinroq qayta urinib ko\'ring.',
            'ru': 'Извините, произошла ошибка во время анализа. Пожалуйста, попробуйте позже.',
            'en': 'Sorry, an error occurred during analysis. Please try again later.'
        };
        resultBox.textContent = errorMessages[language] || errorMessages['en'];
    }
}

/**
 * Sends a message to the chatbot backend and displays the response
 */
async function sendMessage() {
    const chatInput = document.getElementById('chatInput');
    const chatMessages = document.getElementById('chatMessages');
    const message = chatInput.value.trim();

    if (!message) {
        return;
    }

    // Add user message to chat
    addMessage(message, 'user');
    chatInput.value = '';

    // Show loading indicator
    const texts = getChatUITexts();
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'message bot loading';
    loadingDiv.textContent = texts.loading;
    loadingDiv.id = 'loadingMessage';
    chatMessages.appendChild(loadingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
        const response = await fetch(`${API_URL}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: message })
        });

        // Remove loading indicator
        const loadingElement = document.getElementById('loadingMessage');
        if (loadingElement) {
            loadingElement.remove();
        }

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        addMessage(data.response, 'bot');

    } catch (error) {
        // Remove loading indicator
        const loadingElement = document.getElementById('loadingMessage');
        if (loadingElement) {
            loadingElement.remove();
        }

        console.error('Chat error:', error);
        const texts = getChatUITexts();
        addMessage(texts.error, 'bot');
    }
}

/**
 * Adds a message to the chat display with markdown bold rendering
 * @param {string} text - Message text
 * @param {string} sender - 'user' or 'bot'
 */
function addMessage(text, sender) {
    const chatMessages = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}`;
    messageDiv.innerHTML = renderMarkdownBold(text);
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

/**
 * Handle Enter key press in chat input
 */
document.addEventListener('DOMContentLoaded', function() {
    const chatInput = document.getElementById('chatInput');
    if (chatInput) {
        chatInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });
    }
});

/**
 * Sends contact form data (simulated - no backend endpoint yet)
 */
function sendContact() {
    const name = document.getElementById('contactName').value.trim();
    const message = document.getElementById('contactMessage').value.trim();
    const resultDiv = document.getElementById('contactResult');
    
    const lang = detectLanguage();
    
    const texts = {
        'uz': {
            success: 'Xabaringiz yuborildi! Tez orada javob beramiz.',
            error: 'Iltimos, barcha maydonlarni to\'ldiring.'
        },
        'ru': {
            success: 'Сообщение отправлено! Мы ответим вам в ближайшее время.',
            error: 'Пожалуйста, заполните все поля.'
        },
        'en': {
            success: 'Message sent! We will respond soon.',
            error: 'Please fill in all fields.'
        }
    };
    
    const t = texts[lang] || texts['en'];
    
    if (!name || !message) {
        resultDiv.textContent = t.error;
        resultDiv.style.color = '#ef4444';
        return;
    }
    
    // Simulate sending (no actual backend endpoint for contact yet)
    resultDiv.textContent = t.success;
    resultDiv.style.color = '#10b981';
    
    // Clear form
    document.getElementById('contactName').value = '';
    document.getElementById('contactMessage').value = '';
}
