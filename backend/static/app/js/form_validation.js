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
function toggleNextButton(enabled, currentStepNumber, urlToNextStep) {
    const nextButton = document.querySelector('.next-button');
    let currentStep;
    let nextStep;

    if (currentStepNumber == 3) {
        currentStep = document.querySelector(`.step-${currentStepNumber}`);
        nextStep = document.querySelector(`.step-4\\.1`);
    } else if (currentStepNumber == 4.1) {
        currentStep = document.querySelector(`.step-4\\.1`);
        nextStep = document.querySelector(`.step-4\\.2`);
    } else if (currentStepNumber == 4.2) {
        currentStep = document.querySelector(`.step-4\\.2`);
        nextStep = document.querySelector(`.step-5`);
    } else {
        currentStep = document.querySelector(`.step-${currentStepNumber}`);
        nextStep = document.querySelector(`.step-${currentStepNumber+1}`);
    }

    if (enabled) {
        nextButton.classList.remove('disabled');

        currentStep.classList.remove('headerCurrent');
        currentStep.classList.add('headerCompleted');
        if (nextStep) {
            if (!nextStep.classList.contains('headerCompleted')) {
                nextStep.classList.add('headerCurrent');
                nextStep.href = urlToNextStep;
            }
        }
    } else {
        nextButton.classList.add('disabled');
    }
}

// Функция для сброса стиля ячеек при изменении
function resetCellStyle(event) {
    event.target.classList.remove('success', 'error');
    event.target.classList.add('modified');
}

// Функция для настройки валидации формы
function setupFormValidation(fieldsToCheck, formId, currentStepNumber, urlToNextStep) {
    const form = document.getElementById(formId);
    if (!form) {
        console.error(`Form with id ${formId} not found.`);
        return;
    }

    // Добавляем обработчики событий для сброса стиля ячеек при изменении
    fieldsToCheck.forEach(field => {
        const inputs = document.getElementsByName(field);
        inputs.forEach(input => {
            input.addEventListener('input', resetCellStyle);
        });
    });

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
            toggleNextButton(isValid, currentStepNumber, urlToNextStep);
            updateScore(data);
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
        inputs.forEach((input, index) => {
            if (Array.isArray(result[field]) ? result[field][index] : result[field]) {
                input.classList.remove('error', 'modified');
                input.classList.add('success');
            } else {
                input.classList.remove('success', 'modified');
                input.classList.add('error');
            }
        });
    });
}

// Функция для подсчета количества True и обновления счета в HTML
function updateScore(data) {
    let count = 0;
    let total = 0;
    for (const key in data) {
        if (Array.isArray(data[key])) {
            data[key].forEach(value => {
                if (value === true) {
                    count++;
                }
                total++;
            });
        } else {
            if (data[key] === true) {
                count++;
            }
            total++;
        }
    }
    const scoreElement = document.getElementById('score');
    scoreElement.textContent = `Балл: ${count}/${total}`;
}
