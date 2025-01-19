async function pasteFromClipboard() {
    try {
        const text = await navigator.clipboard.readText();
        const rows = text.trim().split('\n');
        const tableRows = document.querySelectorAll('#tableLeft tbody tr');

        rows.forEach((row, rowIndex) => {
            const cells = row.split('\t');
            const inputCells = tableRows[rowIndex].querySelectorAll('input');

            cells.forEach((cell, cellIndex) => {
                if (inputCells[cellIndex]) {
                    const sanitizedValue = cell.trim().replace(',', '.');
                    inputCells[cellIndex].value = sanitizedValue;

                    inputCells[cellIndex].classList.remove('success', 'error');
                    inputCells[cellIndex].classList.add('modified');
                }
            });
        });
    } catch (err) {
        console.error('Failed to read clipboard contents: ', err);
    }
}


document.getElementById('pasteButton').addEventListener('click', async function(event) {
    event.preventDefault(); // Отключаем стандартное поведение кнопки
    await pasteFromClipboard();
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
        localStorage.setItem(group, JSON.stringify(groups[group]));
    });
}
