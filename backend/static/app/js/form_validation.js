// Функция для проверки, все ли поля успешно прошли проверку
function checkFormValidity(fieldsToCheck) {
    for (let field of fieldsToCheck) {
        const inputs = document.getElementsByName(field);
        for (let i = 0; i < inputs.length; i++) {
            if (!inputs[i].classList.contains('success')) {
                return false; // Если хотя бы одно поле не прошло проверку, возвращаем false
            }
        }
    }
    return true;
}

// Функция для управления активацией кнопки "Далее"
function toggleNextButton(enabled) {
    const nextButton = document.querySelector('.next-button');
    if (enabled) {
        nextButton.classList.remove('disabled');
    } else {
        nextButton.classList.add('disabled');
    }
}

// Функция для настройки валидации формы
function setupFormValidation(fieldsToCheck, formId) {
    const form = document.getElementById(formId);
    if (!form) {
        console.error(`Form with id ${formId} not found.`);
        return;
    }

    form.addEventListener('submit', function(event) {
        event.preventDefault(); // Предотвращаем отправку формы

        const formData = new FormData(this);

        fetch(this.action, {
            method: 'POST',
            body: formData,
            headers: {
                'X-CSRFToken': formData.get('csrfmiddlewaretoken') // Для защиты от CSRF
            }
        })
        .then(response => response.json())
        .then(data => {
            highlightCells(data, fieldsToCheck);
            const isValid = checkFormValidity(fieldsToCheck);
            toggleNextButton(isValid); // Активируем кнопку "Далее", если форма валидна
        })
        .catch(error => {
            console.error('Error during form submission:', error);
        });
    });
}

// Функция для подсветки ячеек таблицы в зависимости от результатов валидации
function highlightCells(result, fieldsToHighlight) {
    fieldsToHighlight.forEach(field => {
        const inputs = document.getElementsByName(field);
        inputs.forEach(input => {
            if (result[field]) {
                input.classList.remove('error');
                input.classList.add('success');
            } else {
                input.classList.remove('success');
                input.classList.add('error');
            }
        });
    });
}
