//Отображение и скрытие чатбота
document.addEventListener("DOMContentLoaded", function () {
  const chatBtn = document.getElementById('chatBtn');
  const chatBot = document.getElementById('chatBot');
  const chatClose = document.getElementById('chatClose');

  chatBtn.addEventListener('click', function () {
    if (!chatBot.classList.contains('hidden')) {
      chatBot.classList.add('hidden');
    } else {
      chatBot.classList.remove('hidden');
    }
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
