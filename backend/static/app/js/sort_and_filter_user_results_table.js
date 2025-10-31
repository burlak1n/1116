document.addEventListener('DOMContentLoaded', function() {
    const tableHeaders = document.querySelectorAll('.sortable-header');
    let currentSortHeader = null;
    let currentSortOrder = '';
    const examFilter = document.getElementById('exam-filter');
    let initialTableData = [];  // Для хранения исходных данных

    // Функция для получения текущих параметров сортировки и фильтра
    function getCurrentParams() {
        return {
            sort: currentSortHeader ? currentSortHeader.getAttribute('data-sort') : '',
            order: currentSortOrder,
            filter: examFilter ? examFilter.value : ''
        };
    }

    // Функция для обновления таблицы с учетом параметров запроса
    function updateTable(params) {
        fetch(`/accounts/profile/ajax/?sort=${encodeURIComponent(params.sort)}&order=${encodeURIComponent(params.order)}&filter=${encodeURIComponent(params.filter)}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error('Network response was not ok');
                }
                return response.json();
            })
            .then(data => {
                if (initialTableData.length === 0) {
                    initialTableData = data.results;  // Сохраняем исходные данные при первой загрузке
                }
                renderTable(data.results);
            })
            .catch(error => console.error('Error fetching results:', error));
    }

    // Функция для рендеринга таблицы
    function renderTable(data) {
        const resultsBody = document.getElementById('results-body');
        if (!resultsBody) return;
        resultsBody.innerHTML = '';

        data.forEach((result, index) => {
            const row = document.createElement('tr');
            row.setAttribute('data-exam', result.exam || ''); // Добавляем атрибут data-exam, заменяем null на пустую строку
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

        // Применяем фильтрацию на клиенте
        applyFilter();
    }

    function applyFilter() {
        if (!examFilter) return;
        const selectedExam = examFilter.value;
        const rows = document.querySelectorAll('#results-body tr');

        rows.forEach(row => {
            const exam = row.getAttribute('data-exam').trim();

            // Если выбрано "Все занятия", показываем все строки, включая те, у которых exam пустое
            if (selectedExam === 'all') {
                row.style.display = '';
            } else if (!exam) {
                // Скрываем строки с пустыми значениями, если выбран конкретный экзамен
                row.style.display = 'none';
            } else if (exam === selectedExam.trim()) {
                // Показываем только строки с совпадающим exam
                row.style.display = '';
            } else {
                // Скрываем остальные строки
                row.style.display = 'none';
            }
        });

        // Обновляем зебру
        updateZebraStripes();
    }

    function updateZebraStripes() {
        const visibleRows = Array.from(document.querySelectorAll('#results-body tr'))
                                .filter(row => row.style.display !== 'none');
        visibleRows.forEach((row, index) => {
            if (index % 2 === 0) {
                row.style.backgroundColor = 'rgb(220, 230, 240)'; // Цвет для четных строк
            } else {
                row.style.backgroundColor = 'rgb(243, 244, 246)'; // Цвет для нечетных строк
            }
        });
    }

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

                    // Возвращаем таблицу к исходному состоянию
                    renderTable(initialTableData);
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

            // Обновляем таблицу с учетом сортировки и фильтра, если сортировка активна
            if (newSort) {
                updateTable(getCurrentParams());
            }
        });
    });

    if (examFilter) {
        examFilter.addEventListener('change', function() {
            // Обновляем таблицу с учетом текущего фильтра и сортировки
            updateTable(getCurrentParams());
        });
    }

    // Изначальный запрос при загрузке страницы
    if (document.getElementById('results-body')) {
        updateTable(getCurrentParams());
    }
});
