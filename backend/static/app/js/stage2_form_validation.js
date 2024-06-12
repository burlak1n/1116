document.getElementById('experimentForm').addEventListener('submit', function(event) {
    event.preventDefault(); // Отменяем отправку формы

    const formData = new FormData(this);

    fetch("/experiment-planning/2/", {
        method: 'POST',
        body: formData,
        headers: {
            'X-CSRFToken': formData.get('csrfmiddlewaretoken') // Для защиты от CSRF
        }
    })
    .then(response => response.json())
    .then(data => {
        // Обработка ответа сервера и выделение ячеек
        highlightCells(data);
    })
});

function highlightCells(result) {
    const fields = ['central', 'variation_interval', 'positive_level', 'negative_level'];
    fields.forEach(field => {
        document.getElementsByName(field).forEach((input, index) => {
            if (result[field][index]) {
                input.classList.remove('error');
                input.classList.add('success');
            } else {
                input.classList.remove('success');
                input.classList.add('error');
            }
        });
    });
}
