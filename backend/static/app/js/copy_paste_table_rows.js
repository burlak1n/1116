let copiedData = [];

function copyRow(button) {
    const row = button.parentNode.parentNode;
    const table = row.closest('table');
    const headerCells = Array.from(table.querySelectorAll('thead td'));
    const startIndex = headerCells.findIndex(cell => cell.innerText === 'y1');

    if (startIndex !== -1) {
        copiedData = Array.from(row.cells).slice(startIndex, -1).map(cell => cell.innerText);
    } else {
        console.error("Столбец 'y1' не найден в шапке");
    }
}

function pasteRow(button) {
    if (copiedData.length > 0) {
        const row = button.parentNode.parentNode;
        const inputs = row.querySelectorAll('input');
        inputs.forEach((input, index) => {
            let value = copiedData[index];
            if (!isNaN(value.replace(',', '.'))) {
                value = value.replace(',', '.');
            }
            input.value = value;
        });
        saveFormData();
        copiedData = []; // Очищаем данные после вставки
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
        localStorage.setItem(group, JSON.stringify(groups[group]));
    });
}
