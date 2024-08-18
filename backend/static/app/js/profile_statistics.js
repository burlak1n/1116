document.addEventListener("DOMContentLoaded", function () {
    const personalChartCanvas = document.getElementById("personalStatChart");
    const chartContainer = personalChartCanvas.parentNode;
    const attemptSelector = document.createElement("select");

    attemptSelector.id = "attemptSelector";

    chartContainer.insertBefore(attemptSelector, personalChartCanvas.nextSibling);
    let personalChart, sessionChart, commonChart;
    attemptSelector.classList.add("chart-selector");


    // Set fixed size for canvas elements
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

    const fetchAndRenderStats = (attemptNum = null) => {
        let url = '/accounts/profile/statistics/';
        if (attemptNum !== null) {
            url += `?attempt_num=${attemptNum}`;
        }

        fetch(url)
            .then(response => response.json())
            .then(data => {
                // Populate the attempt selector if not already populated
                if (attemptSelector.options.length === 0) {
                    data.attempts.forEach(attempt => {
                        const option = document.createElement('option');
                        option.value = attempt;
                        option.text = `Попытка ${attempt}`;
                        attemptSelector.appendChild(option);
                    });
                }

                const ctxPersonal = document.getElementById("personalStatChart").getContext("2d");
                const ctxSession = document.getElementById("lastPersonalStatChart").getContext("2d");
                const ctxCommon = document.getElementById("StatChart").getContext("2d");

                const config = (ctx, labels, dataset, title) => {
                    return new Chart(ctx, {
                        type: 'pie',
                        data: {
                            labels: labels,
                            datasets: [{
                                label: "Затрачено минут на этап",
                                data: dataset,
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

                if (personalChart) personalChart.destroy();
                if (sessionChart) sessionChart.destroy();
                if (commonChart) commonChart.destroy();

                personalChart = config(ctxPersonal, data.labels, data.personalStats, "Личная статистика");
                sessionChart = config(ctxSession, data.labels, data.sessionStats, "Статистика последней сессии");
                commonChart = config(ctxCommon, data.labels, data.commonStats, "Средняя статистика по всем ученикам");
            })
            .catch(error => console.error('Error fetching data:', error));
    };

    fetchAndRenderStats();

    attemptSelector.addEventListener('change', function () {
        const selectedAttempt = attemptSelector.value;
        fetchAndRenderStats(selectedAttempt);
    });
});