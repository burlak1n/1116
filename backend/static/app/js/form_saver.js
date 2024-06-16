document.addEventListener("DOMContentLoaded", function() {
    const form = document.getElementById('experimentForm');

    // Загружаем сохраненные данные
    loadFormData();

    // Сохраняем данные при изменении ячеек
    form.addEventListener('input', function() {
        saveFormData();
        console.log("Input event detected. Saving form data...");
    });

    function saveFormData() {
        const groups = {};
        document.querySelectorAll('[data-save-group]').forEach(input => {
            const group = input.getAttribute('data-save-group');
            if (!groups[group]) {
                groups[group] = [];
            }
            groups[group].push(input.value);
        });

        Object.keys(groups).forEach(group => {
            sessionStorage.setItem(group, JSON.stringify(groups[group]));
        });
    }

    function loadFormData() {
        document.querySelectorAll('[data-save-group]').forEach(input => {
            const group = input.getAttribute('data-save-group');
            const savedData = JSON.parse(sessionStorage.getItem(group) || '[]');
            const inputs = document.querySelectorAll(`[data-save-group="${group}"]`);

            inputs.forEach((input, index) => {
                if (savedData[index]) {
                    input.value = savedData[index];
                }
            });
        });
    }
});
