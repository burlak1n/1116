document.getElementById('experimentForm').addEventListener('submit', function(event) {
    event.preventDefault(); // Предотвращаем отправку формы по умолчанию

    // Получаем данные из формы
    var formData = new FormData(this);

    // Отправляем AJAX запрос
    var xhr = new XMLHttpRequest();
    xhr.open('POST', this.action, true);
    xhr.setRequestHeader('X-CSRFToken', formData.get('csrfmiddlewaretoken')); // Устанавливаем CSRF токен
    xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest'); // Указываем, что это AJAX запрос

    xhr.onload = function() {
        if (xhr.status >= 200 && xhr.status < 300) {
            var response = JSON.parse(xhr.responseText);
            for (var key in response) {
                if (response.hasOwnProperty(key)) {
                    var input = document.querySelector('input[name="' + key + '"]');
                    if (response[key]) {
                        input.classList.remove('error');
                        input.classList.add('success');
                    } else {
                        input.classList.remove('success');
                        input.classList.add('error');
                    }
                }
            }
        }
    };

    // Отправляем данные формы на сервер
    xhr.send(formData);
});
