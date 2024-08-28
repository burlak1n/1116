document.addEventListener("DOMContentLoaded", function () {
    const personalChartCanvas = document.getElementById("personalStatChart");
    const chartContainer = personalChartCanvas.parentNode;
    const attemptSelector = document.createElement("select");

    attemptSelector.id = "attemptSelector";
    chartContainer.insertBefore(attemptSelector, personalChartCanvas.nextSibling);
    let personalChart, sessionChart, commonChart;
    attemptSelector.classList.add("chart-selector");

    const fixedChartWidth = 350;
    const fixedChartHeight = 350;

    personalChartCanvas.width = fixedChartWidth;
    personalChartCanvas.height = fixedChartHeight;

    const ctxSession = document.getElementById("lastPersonalStatChart");
    ctxSession.width = fixedChartWidth;
    ctxSession.height = fixedChartHeight;

    const ctxCommon = document.getElementById("StatChart");
    ctxCommon.width = fixedChartWidth;
    ctxCommon.height = fixedChartHeight;

    const generateDefaultColors = (numColors) => {
        const baseColors = [
            'rgba(75, 192, 192, 0.6)',
            'rgba(54, 162, 235, 0.6)',
            'rgba(255, 206, 86, 0.6)',
            'rgba(255, 99, 132, 0.6)',
            'rgba(153, 102, 255, 0.6)',
            'rgba(255, 159, 64, 0.6)',
            'rgba(199, 199, 199, 0.6)'
        ];

        const colors = [];
        for (let i = 0; i < numColors; i++) {
            colors.push(baseColors[i % baseColors.length]);
        }
        return colors;
    };

    const createChart = (ctx, labels, dataset, title) => {
        const colors = generateDefaultColors(dataset.length);
        return new Chart(ctx, {
            type: 'pie',
            data: {
                labels: labels,
                datasets: [{
                    label: "Затрачено минут на этап",
                    data: dataset,
                    backgroundColor: colors, // Используем палитру с подобранными цветами
                    borderWidth: 0.5,
                }]
            },
            options: {
                responsive: false,
                plugins: {
                    legend: { position: 'top' },
                    title: {
                        display: true,
                        text: title,
                        font: {
                            size: 16,
                        }
                    }
                }
            }
        });
    };

    const fetchAndRenderStats = (attemptNum = null) => {
        let url = '/accounts/profile/statistics/';
        if (attemptNum !== null) {
            url += `?attempt_num=${attemptNum}`;
        }

        fetch(url)
            .then(response => response.json())
            .then(data => {
                if (attemptSelector.options.length === 0) {
                    data.attempts.forEach(attempt => {
                        const option = document.createElement('option');
                        option.value = attempt;
                        option.text = `Попытка ${attempt}`;
                        attemptSelector.appendChild(option);
                    });

                    const ctxSession = document.getElementById("lastPersonalStatChart").getContext("2d");
                    const ctxCommon = document.getElementById("StatChart").getContext("2d");

                    sessionChart = createChart(ctxSession, data.labels, data.sessionStats, "Статистика последнего контрольного режима");
                    commonChart = createChart(ctxCommon, data.labels, data.commonStats, "Статистика по всем пользователям");
                }

                const ctxPersonal = personalChartCanvas.getContext("2d");
                const colors = generateDefaultColors(data.personalStats.length);

                if (personalChart) {
                    personalChart.data.datasets[0].data = data.personalStats;
                    personalChart.data.datasets[0].backgroundColor = colors;
                    personalChart.update();
                } else {
                    personalChart = createChart(ctxPersonal, data.labels, data.personalStats, "Личная статистика");
                }
            })
            .catch(error => console.error('Error fetching data:', error));
    };

    fetchAndRenderStats();

    attemptSelector.addEventListener('change', function () {
        const selectedAttempt = attemptSelector.value;
        fetchAndRenderStats(selectedAttempt);
    });
});

document.addEventListener("DOMContentLoaded", function () {
    const attemptSelector = document.getElementById("attemptSelector");

    attemptSelector.addEventListener("change", function () {
        // После изменения опции возвращаем селектор в исходное состояние
        attemptSelector.blur();
    });
});
