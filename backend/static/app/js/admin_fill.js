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
        const valList = Array.isArray(values) ? values : [values];
        const inputs = document.querySelectorAll(`[name="${fieldName}"], [data-save-group="${fieldName}"]`);
        if (inputs.length === 0) continue;

        if (inputs[0].type === 'radio') {
            const valueToSelect = valList[0] != null ? String(valList[0]) : '';
            inputs.forEach((el) => {
                el.checked = el.value === valueToSelect;
                el.dispatchEvent(new Event('change', { bubbles: true }));
            });
            continue;
        }
        if (inputs[0].type === 'checkbox') {
            const setValues = new Set(valList.map((v) => String(v)));
            inputs.forEach((el) => {
                el.checked = setValues.has(el.value) || setValues.has(String(el.value));
                el.dispatchEvent(new Event('change', { bubbles: true }));
            });
            continue;
        }

        inputs.forEach((input, index) => {
            const val = index < valList.length ? valList[index] : '';
            input.value = val != null && val !== undefined ? val : '';
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
        });
    }
}
