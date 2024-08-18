document.addEventListener("DOMContentLoaded", function() {
    const form = document.getElementById('experimentForm');

    // Загружаем сохраненные данные
    loadFormData();

    // Сохраняем данные при изменении ячеек
    form.addEventListener('input', function() {
        saveFormData();
        console.log("Input event detected. Saving form data...");
    });

    form.addEventListener('change', function() {
        saveFormData();
        console.log("Change event detected. Saving form data...");
    });

    function saveFormData() {
        const groups = {};
        document.querySelectorAll('[data-save-group]').forEach(input => {
            const group = input.getAttribute('data-save-group');
            if (!groups[group]) {
                groups[group] = [];
            }

            if (input.type === 'checkbox' || input.type === 'radio') {
                groups[group].push({ value: input.value, checked: input.checked });
            } else {
                // Сохраняем пустое значение как null
                groups[group].push(input.value === '' ? null : input.value);
            }
        });

        Object.keys(groups).forEach(group => {
            localStorage.setItem(group, JSON.stringify(groups[group]));
        });
    }

    function loadFormData() {
        document.querySelectorAll('[data-save-group]').forEach(input => {
            const group = input.getAttribute('data-save-group');
            const savedData = JSON.parse(localStorage.getItem(group) || '[]');

            if (savedData.length > 0) {
                const inputs = document.querySelectorAll(`[data-save-group="${group}"]`);

                inputs.forEach((input, index) => {
                    if (savedData[index] !== undefined && savedData[index] !== null) {
                        if (input.type === 'checkbox' || input.type === 'radio') {
                            input.checked = savedData[index].checked;
                        } else {
                            input.value = savedData[index];
                        }
                    } else if (savedData[index] === null) {
                        // Если значение null, оставляем поле пустым
                        input.value = '';
                    }
                });
            }
        });
    }
});
