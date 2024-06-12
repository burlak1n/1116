document.addEventListener("DOMContentLoaded", function() {
    const form = document.getElementById('experimentForm');

    // Загружаем сохраненные данные
    loadFormData();

    // Сохраняем данные при изменении ячеек
    form.addEventListener('input', function() {
        saveFormData();
    });

    function saveFormData() {
        const central = Array.from(document.getElementsByName('central')).map(input => input.value);
        const variation_interval = Array.from(document.getElementsByName('variation_interval')).map(input => input.value);
        const positive_level = Array.from(document.getElementsByName('positive_level')).map(input => input.value);
        const negative_level = Array.from(document.getElementsByName('negative_level')).map(input => input.value);

        sessionStorage.setItem('central', JSON.stringify(central));
        sessionStorage.setItem('variation_interval', JSON.stringify(variation_interval));
        sessionStorage.setItem('positive_level', JSON.stringify(positive_level));
        sessionStorage.setItem('negative_level', JSON.stringify(negative_level));
    }

    function loadFormData() {
        const central = JSON.parse(sessionStorage.getItem('central') || '[]');
        const variation_interval = JSON.parse(sessionStorage.getItem('variation_interval') || '[]');
        const positive_level = JSON.parse(sessionStorage.getItem('positive_level') || '[]');
        const negative_level = JSON.parse(sessionStorage.getItem('negative_level') || '[]');

        document.getElementsByName('central').forEach((input, index) => {
            if (central[index]) {
                input.value = central[index];
            }
        });

        document.getElementsByName('variation_interval').forEach((input, index) => {
            if (variation_interval[index]) {
                input.value = variation_interval[index];
            }
        });

        document.getElementsByName('positive_level').forEach((input, index) => {
            if (positive_level[index]) {
                input.value = positive_level[index];
            }
        });

        document.getElementsByName('negative_level').forEach((input, index) => {
            if (negative_level[index]) {
                input.value = negative_level[index];
            }
        });
    }
});
