document.addEventListener('DOMContentLoaded', (event) => {
    let activityChartBottom = null;

    const createChart = (chartEl, data) => {
        const ctx = chartEl.getContext('2d');
        const currentUserIndex = data.users.indexOf(data.current_user_label);

        return new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.users,
                datasets: [{
                    label: 'Количество пройденных этапов',
                    data: data.completed_steps,
                    backgroundColor: data.users.map((user, index) =>
                        index === currentUserIndex ? 'rgba(54, 162, 235, 0.4)' : 'rgba(143, 213, 149, 0.4)'
                    ),
                    borderColor: data.users.map((user, index) =>
                        index === currentUserIndex ? 'rgba(54, 162, 235, 1)' : 'rgba(143, 213, 149, 1)'
                    ),
                    borderWidth: 1
                }]
            },
            options: {
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1,
                            callback: function(value) {
                                if (Number.isInteger(value)) {
                                    return value;
                                }
                            }
                        }
                    }
                },
                plugins: {
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.dataset.label || '';
                                const value = Math.round(context.parsed.y);
                                return `${label}: ${value}`;
                            }
                        }
                    }
                }
            }
        });
    };

    const fetchActivityData = (chartEl, chartInstance) => {
        const apiUrl = '/experiment-planning/activity/';
        if (!chartEl) return;
        
        fetch(apiUrl)
            .then(response => response.json())
            .then(data => {
                if (chartInstance) {
                    chartInstance.destroy();
                }
                activityChartBottom = createChart(chartEl, data);
            })
            .catch(error => console.error('Error fetching activity data:', error));
    };

    const activityChartBottomEl = document.getElementById('activityChartBottom');

    if (activityChartBottomEl) {
        fetchActivityData(activityChartBottomEl, activityChartBottom);
    }

});
