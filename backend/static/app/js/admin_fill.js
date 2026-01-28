document.addEventListener('DOMContentLoaded', function() {
    const adminFillBtn = document.getElementById('adminFillBtn');
    if (!adminFillBtn) return;

    adminFillBtn.addEventListener('click', function() {
        const stage = window.currentStage;
        if (!stage) {
            alert('Не удалось определить текущий этап');
            return;
        }

        fetch(`/admin/get-correct-values/?stage=${stage}`)
            .then(response => response.json())
            .then(data => {
                if (data.error) {
                    alert('Ошибка: ' + data.error);
                    return;
                }

                fillFormWithValues(data.correct_values);
                adminFillBtn.textContent = 'Заполнено!';
                adminFillBtn.classList.remove('bg-green-700', 'hover:bg-green-800');
                adminFillBtn.classList.add('bg-gray-400', 'cursor-not-allowed');
                adminFillBtn.style.color = 'white';
                adminFillBtn.disabled = true;
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Ошибка при получении правильных значений');
            });
    });
});

function fillFormWithValues(correctValues) {
    for (const [fieldName, values] of Object.entries(correctValues)) {
        if (Array.isArray(values)) {
            if (values.length === 1) {
                const singleValue = values[0];
                const input = document.querySelector(`[name="${fieldName}"], [data-save-group="${fieldName}"]`);
                if (input) {
                    if (input.type === 'text' || input.type === 'number') {
                        input.value = singleValue;
                        input.dispatchEvent(new Event('input', { bubbles: true }));
                        input.dispatchEvent(new Event('change', { bubbles: true }));
                    } else if (input.type === 'radio') {
                        const radio = document.querySelector(`[name="${fieldName}"][value="${singleValue}"]`);
                        if (radio) radio.checked = true;
                    }
                }
            } else {
                const inputs = document.querySelectorAll(`[name="${fieldName}"], [data-save-group="${fieldName}"]`);
                inputs.forEach((input, index) => {
                    if (index < values.length && values[index] !== null && values[index] !== undefined) {
                        if (input.type === 'checkbox') {
                            const valueToCheck = String(values[index]);
                            if (input.value === valueToCheck || input.value === values[index]) {
                                input.checked = true;
                            }
                        } else {
                            input.value = values[index];
                            input.dispatchEvent(new Event('input', { bubbles: true }));
                            input.dispatchEvent(new Event('change', { bubbles: true }));
                        }
                    }
                });
            }
        } else {
            const input = document.querySelector(`[name="${fieldName}"], [data-save-group="${fieldName}"]`);
            if (input) {
                if (input.type === 'radio') {
                    const radio = document.querySelector(`[name="${fieldName}"][value="${values}"]`);
                    if (radio) radio.checked = true;
                } else {
                    input.value = values;
                    input.dispatchEvent(new Event('input', { bubbles: true }));
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                }
            }
        }
    }
}
