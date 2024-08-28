document.getElementById('exam-filter').addEventListener('change', function() {
    var selectedExam = this.value;
    var rows = document.querySelectorAll('#results-body tr');

    rows.forEach(function(row) {
        var exam = row.getAttribute('data-exam');

        if (exam === null || exam.trim() === '') {
            row.style.display = (selectedExam === 'all') ? '' : 'none';
        } else {
            exam = exam.trim();
            if (selectedExam === 'all' || exam === selectedExam.trim()) { // Сравнение после удаления пробелов
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        }
    });

    console.log('Selected Exam:', selectedExam);
    rows.forEach(function(row) {
        console.log('Row Exam:', row.getAttribute('data-exam'));
    });
});
