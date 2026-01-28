document.addEventListener('DOMContentLoaded', (event) => {
    let activityChartBottom = null;
    let currentUserLabel = null;
    let websocket = null;

    const createChart = (chartEl, data) => {
        const ctx = chartEl.getContext('2d');
        const currentUserIndex = data.users.indexOf(currentUserLabel);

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

    const updateChart = (data) => {
        const activityChartBottomEl = document.getElementById('activityChartBottom');
        if (!activityChartBottomEl) return;
        
        if (activityChartBottom) {
            activityChartBottom.destroy();
        }
        activityChartBottom = createChart(activityChartBottomEl, data);
    };

    const fetchActivityData = (chartEl, chartInstance) => {
        const apiUrl = '/experiment-planning/activity/';
        if (!chartEl) return;
        
        fetch(apiUrl)
            .then(response => response.json())
            .then(data => {
                currentUserLabel = data.current_user_label;
                if (chartInstance) {
                    chartInstance.destroy();
                }
                activityChartBottom = createChart(chartEl, data);
            })
            .catch(error => console.error('Error fetching activity data:', error));
    };

    const connectWebSocket = () => {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/activity/`;
        
        websocket = new WebSocket(wsUrl);
        
        websocket.onopen = function(event) {
            console.log('WebSocket connected');
        };
        
        websocket.onmessage = function(event) {
            const data = JSON.parse(event.data);
            updateChart(data);
        };
        
        websocket.onerror = function(error) {
            console.error('WebSocket error:', error);
        };
        
        websocket.onclose = function(event) {
            console.log('WebSocket disconnected, reconnecting...');
            setTimeout(connectWebSocket, 3000);
        };
    };

    const activityChartBottomEl = document.getElementById('activityChartBottom');

    if (activityChartBottomEl) {
        fetchActivityData(activityChartBottomEl, activityChartBottom);
        connectWebSocket();
    }

    window.addEventListener('beforeunload', function() {
        if (websocket) {
            websocket.close();
        }
    });

});
