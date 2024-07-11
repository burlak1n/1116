document.addEventListener("DOMContentLoaded", function () {
    fetch('/accounts/profile/statistics/')
        .then(response => response.json())
        .then(data => {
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

            config(ctxPersonal, data.labels, data.personalStats, "Личная статистика");
            config(ctxSession, data.labels, data.sessionStats, "Статистика последней сессии");
            config(ctxCommon, data.labels, data.commonStats, "Средняя статистика по всем ученикам");
        })
        .catch(error => console.error('Error fetching data:', error));
});
