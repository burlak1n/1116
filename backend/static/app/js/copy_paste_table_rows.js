let copiedData = [];

function copyRow(button) {
    const row = button.parentNode.parentNode;
    copiedData = Array.from(row.cells).slice(3, -1).map(cell => cell.innerText);
}

function pasteRow(button) {
    if (copiedData.length > 0) {
        const row = button.parentNode.parentNode;
        const inputs = row.querySelectorAll('input');
        inputs.forEach((input, index) => {
            input.value = copiedData[index];
        });
        saveFormData();
        copiedData = []; // Очищаем данные после вставки, если нужно
    }
}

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
