document.addEventListener('DOMContentLoaded', function() {
    const tableHeaders = document.querySelectorAll('.sortable-header');
    let currentSortHeader = null;
    let currentSortOrder = '';

    tableHeaders.forEach(header => {
        header.addEventListener('click', function() {
            const sortColumn = this.getAttribute('data-sort');
            let newSort = '';

            // Удаляем сортировку и активное состояние у всех заголовков
            tableHeaders.forEach(h => {
                if (h !== this) {
                    h.classList.remove('asc', 'desc', 'active');
                }
            });

            if (this === currentSortHeader) {
                // Если нажата та же колонка
                if (currentSortOrder === 'desc') {
                    newSort = 'asc'; // Сортировка по возрастанию
                    this.classList.remove('desc');
                    this.classList.add('asc');
                } else if (currentSortOrder === 'asc') {
                    newSort = ''; // Отмена сортировки
                    this.classList.remove('asc');
                } else {
                    newSort = 'desc'; // Первое нажатие
                    this.classList.add('desc');
                }
            } else {
                // Нажат другой заголовок
                newSort = 'desc'; // Первое нажатие на новый столбец
                this.classList.add('desc');
                currentSortHeader = this;
            }

            // Обновляем текущее состояние сортировки
            currentSortOrder = newSort;

            if (newSort) {
                fetch(`/accounts/profile/ajax?sort=${encodeURIComponent(sortColumn)}&order=${encodeURIComponent(newSort)}`)
                    .then(response => {
                        if (!response.ok) {
                            throw new Error('Network response was not ok');
                        }
                        return response.json();
                    })
                    .then(data => updateTable(data))
                    .catch(error => console.error('Error fetching sorted results:', error));
            } else {
                // Если отмена сортировки, отправляем запрос без фильтров
                fetch('/accounts/profile/ajax')
                    .then(response => {
                        if (!response.ok) {
                            throw new Error('Network response was not ok');
                        }
                        return response.json();
                    })
                    .then(data => updateTable(data))
                    .catch(error => console.error('Error fetching default results:', error));

                // Сбрасываем текущий заголовок и состояние сортировки
                currentSortHeader = null;
                currentSortOrder = '';
            }
        });
    });

    function updateTable(data) {
        const resultsBody = document.getElementById('results-body');
        resultsBody.innerHTML = '';

        data.results.forEach((result, index) => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td class="cellInactive2 px-5 py-4">${index + 1}</td>
                <td class="cellInactive2 px-5 py-4">${result.user.first_name}</td>
                <td class="cellInactive2 px-5 py-4">${result.user.study_group}</td>
                <td class="cellInactive2 px-5 py-4">${result.regression_description}</td>
                <td class="cellInactive2 px-5 py-4">${result.variant_description}</td>
                <td class="cellInactive2 px-5 py-4">${result.attempt_num}</td>
                <td class="cellInactive2 px-5 py-4">${result.duration_formatted}</td>
                <td class="cellInactive2 px-5 py-4">${result.formatted_date}</td>
                <td class="cellInactive2 px-5 py-4">${result.mistakes}</td>
                <td class="cellInactive2 px-5 py-4">${result.score}</td>
                <td class="cellInactive2 px-5 py-4">${result.exam}</td>
            `;
            resultsBody.appendChild(row);
        });
    }
});
