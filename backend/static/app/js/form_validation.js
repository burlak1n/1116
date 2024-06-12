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
        })
        .catch(error => {
            console.error('Error during form submission:', error);
        });
    });
}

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
