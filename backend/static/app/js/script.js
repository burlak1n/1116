//Отображение и скрытие чатбота
document.addEventListener("DOMContentLoaded", function () {
    const chatBtn = document.getElementById('chatBtn');
    const chatBot = document.getElementById('chatBot');
    const chatClose = document.getElementById('chatClose');
    const sendBtn = document.getElementById('sendBtn');
    const chatWindowContainer = document.getElementById('chatWindowContainer');
    const chatWindow = document.getElementById('chatWindow');
    const inputField = document.querySelector('textarea');

    // Make chatWindow a flex container
    chatWindow.style.display = 'flex';
    chatWindow.style.flexDirection = 'column';

    sendBtn.addEventListener('click', function () {
        sendMessage();
    });

    inputField.addEventListener('keypress', function (event) {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            sendMessage();
        }
    });

    function sendMessage() {
        const inputText = inputField.value.trim();
        if (inputText) {
            displayMessage(inputText, 'user');
            inputField.value = '';
            sendToOllama(inputText);
        }
    }

    async function sendToOllama(prompt) {
        displayMessage("Ожидаю ответа от сервера...", 'loading');

        const urls = ['http://localhost:8000/api/ollama/', 'http://localhost/api/ollama/'];
        const data = {
            model: 'llama3.1',
            prompt: prompt
        };

        for (const url of urls) {
            try {
                const response = await fetch(url, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(data)
                });

                if (response.ok) {
                    const result = await response.json();
                    removeLoadingMessage();
                    displayMessage(result.response, 'bot');
                    return; // Exit the loop if the request is successful
                } else {
                    throw new Error('Server response was not ok.');
                }
            } catch (error) {
                console.error('Error:', error);
            }
        }

        // If both requests fail
        removeLoadingMessage();
        displayMessage("Не удалось получить ответ от бота.", 'bot');
    }

    function displayMessage(message, sender) {
        const messageElement = document.createElement('div');
        messageElement.className = 'w-2/3 px-3 py-2 message'; // Common styles for all messages with added 'message' class
        messageElement.textContent = message;

        if (sender === 'user') {
            messageElement.classList.add('user-message');
        } else if (sender === 'loading') {
            messageElement.classList.add('loading-message');
        } else if (sender === 'bot') {
            messageElement.classList.add('bot-message');
        }

        chatWindow.appendChild(messageElement);
        chatWindowContainer.scrollTop = chatWindowContainer.scrollHeight;
    }

    function removeLoadingMessage() {
        const loadingMessages = document.querySelectorAll('.loading-message');
        loadingMessages.forEach(msg => msg.remove());
    }

    chatBtn.addEventListener('click', function () {
        chatBot.classList.toggle('hidden');
    });

    chatClose.addEventListener('click', function () {
        chatBot.classList.add('hidden');
    });
});


//Отображение и скрытие обратной связи
document.addEventListener("DOMContentLoaded", function () {
  const feedbackBtn = document.getElementById("feedbackBtn");
  const feedback = document.getElementById("feedbackPopUp");
  const feedbackClose = document.getElementById("feedbackClose");

  feedbackBtn.addEventListener("click", function () {
    feedback.classList.remove("hidden");
    feedback.classList.add("flex");
  });

  feedbackClose.addEventListener("click", function () {
    feedback.classList.remove("flex");
    feedback.classList.add("hidden");
  });
});

//Отображение и скрытие инфоблока
const infoBtn = document.getElementById('infoBtn');
const info = document.getElementById('info');
const tableLeft = document.getElementById('tableLeft');

const mediaQuery = window.matchMedia('(min-resolution: 1.25dppx)');

infoBtn.addEventListener('click', function () {
  if (info.classList.contains('hidden')) {
    info.classList.remove('hidden');
    info.classList.add('grid');
  } else {
    info.classList.remove('grid');
    info.classList.add('hidden');
  }

  // Проверяем масштаб экрана и добавляем/удаляем класс для смещения таблицы
  if (mediaQuery.matches && info.classList.contains('grid') && document.getElementById('tableLeft')) {
    tableLeft.classList.add('-translate-x-28');
  } else {
    tableLeft.classList.remove('-translate-x-28');
  }
  
});

// Добавляем обработчик события при изменении масштаба экрана
mediaQuery.addEventListener('change', function(event) {
  if (mediaQuery.matches && info.classList.contains('grid') && document.getElementById('tableLeft')) {
    tableLeft.classList.add('-translate-x-28');
  } else {
    tableLeft.classList.remove('-translate-x-28');
  }
});
