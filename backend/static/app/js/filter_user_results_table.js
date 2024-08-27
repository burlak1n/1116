document.getElementById('exam-filter').addEventListener('change', function() {
    var selectedExam = this.value;
    var rows = document.querySelectorAll('#results-body tr');

    rows.forEach(function(row) {
        var exam = row.getAttribute('data-exam');
        if (exam) {
            exam = exam.trim();
            if (selectedExam === 'all' || exam === selectedExam.trim()) { // Сравнение после удаления пробелов
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        } else {
            console.log('Row without data-exam:', row);
        }
    });

    console.log('Selected Exam:', selectedExam);
    rows.forEach(function(row) {
        console.log('Row Exam:', row.getAttribute('data-exam'));
    });
});
