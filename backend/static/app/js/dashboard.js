document.addEventListener('DOMContentLoaded', (event) => {
    let activityChartBottom = null;
    let currentUserLabel = null;
    let websocket = null;

    const createChart = (chartEl, data) => {
        const ctx = chartEl.getContext('2d');
        const userLabel = data.current_user_label || currentUserLabel;
        const currentUserIndex = data.users.indexOf(userLabel);

        const labels = data.users.map((user, index) => 
            index === currentUserIndex ? `${user} (Вы)` : user
        );

        const stepTicks = [0, 1, 2, 3, 4, 4.1, 4.2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18];
        const maxStep = Math.max(18, ...(data.completed_steps || [0]).map(v => Number(v)));

        const chart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Этапов',
                    data: data.completed_steps,
                    backgroundColor: data.users.map((_, index) =>
                        index === currentUserIndex ? 'rgba(58, 129, 235, 0.6)' : 'rgba(143, 213, 149, 0.4)'
                    ),
                    borderColor: data.users.map((_, index) =>
                        index === currentUserIndex ? 'rgba(58, 129, 235, 1)' : 'rgba(143, 213, 149, 1)'
                    ),
                    borderWidth: data.users.map((_, index) => index === currentUserIndex ? 2 : 1)
                }]
            },
            options: {
                indexAxis: 'y',
                maintainAspectRatio: false,
                animation: { duration: 600 },
                animations: {
                    x: { duration: 600 },
                    y: { duration: 600 }
                },
                scales: {
                    x: {
                        min: 0,
                        max: maxStep,
                        beginAtZero: true,
                        ticks: {
                            stepSize: 0.1,
                            maxTicksLimit: 22,
                            callback: function(value) {
                                const v = stepTicks.find(t => Math.abs(t - value) < 0.05);
                                return v !== undefined ? v : null;
                            }
                        }
                    },
                    y: { reverse: false }
                },
                plugins: {
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const steps = `${context.label}: ${context.parsed.x} этапов`;
                                const mins = context.chart.time_remaining_minutes;
                                const v = mins && mins[context.dataIndex];
                                const lines = [v != null ? `${steps}. Осталось ~${v} мин` : steps];
                                const secs = context.chart.stage_durations_seconds && context.chart.stage_durations_seconds[context.dataIndex];
                                if (secs && secs.length) {
                                    lines.push('По этапам: ' + secs.map(formatSec).join(', '));
                                }
                                return lines;
                            }
                        }
                    }
                }
            }
        });
        chart.time_remaining_minutes = data.time_remaining_minutes || [];
        chart.stage_durations_seconds = data.stage_durations_seconds || [];
        return chart;
    };

    const formatSec = (s) => {
        const m = Math.floor(s / 60);
        const sec = s % 60;
        return `${m}:${String(sec).padStart(2, '0')}`;
    };

    const updateChart = (data) => {
        const activityChartBottomEl = document.getElementById('activityChartBottom');
        if (!activityChartBottomEl) return;

        const userLabel = data.current_user_label || currentUserLabel;
        const currentUserIndex = data.users.indexOf(userLabel);
        const labels = data.users.map((user, index) =>
            index === currentUserIndex ? `${user} (Вы)` : user
        );
        const maxStep = Math.max(18, ...(data.completed_steps || [0]).map(v => Number(v)));

        if (activityChartBottom) {
            activityChartBottom.data.labels = labels;
            activityChartBottom.data.datasets[0].data = data.completed_steps;
            activityChartBottom.data.datasets[0].backgroundColor = data.users.map((_, index) =>
                index === currentUserIndex ? 'rgba(58, 129, 235, 0.6)' : 'rgba(143, 213, 149, 0.4)'
            );
            activityChartBottom.data.datasets[0].borderColor = data.users.map((_, index) =>
                index === currentUserIndex ? 'rgba(58, 129, 235, 1)' : 'rgba(143, 213, 149, 1)'
            );
            activityChartBottom.data.datasets[0].borderWidth = data.users.map((_, index) => index === currentUserIndex ? 2 : 1);
            activityChartBottom.options.scales.x.max = maxStep;
            activityChartBottom.time_remaining_minutes = data.time_remaining_minutes || [];
            activityChartBottom.stage_durations_seconds = data.stage_durations_seconds || [];
            activityChartBottom.update('active');
            return;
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

    const updateChartWithUserLabel = (data) => {
        const apiUrl = '/experiment-planning/activity/';
        fetch(apiUrl)
            .then(response => response.json())
            .then(fullData => {
                currentUserLabel = fullData.current_user_label;
                const chartData = {
                    users: fullData.users,
                    completed_steps: fullData.completed_steps,
                    current_user_label: currentUserLabel,
                    time_remaining_minutes: fullData.time_remaining_minutes,
                    stage_durations_seconds: fullData.stage_durations_seconds
                };
                updateChart(chartData);
            })
            .catch(error => {
                const chartData = {
                    users: data.users,
                    completed_steps: data.completed_steps,
                    current_user_label: currentUserLabel,
                    time_remaining_minutes: data.time_remaining_minutes,
                    stage_durations_seconds: data.stage_durations_seconds
                };
                updateChart(chartData);
            });
    };

    const connectWebSocket = () => {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host;
        const wsUrl = `${protocol}//${host}/ws/activity/`;
        
        websocket = new WebSocket(wsUrl);
        
        websocket.onopen = function(event) {
            console.log('WebSocket connected');
        };
        
        websocket.onmessage = function(event) {
            const data = JSON.parse(event.data);
            updateChart({ ...data, current_user_label: data.current_user_label || currentUserLabel });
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
