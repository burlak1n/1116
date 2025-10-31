document.addEventListener('DOMContentLoaded', (event) => {
    let activityChart = null;

    const fetchActivityData = () => {
        const apiUrl = '/experiment-planning/activity/';
        const activityChartEl = document.getElementById('activityChart');
        if (!activityChartEl) return;
        
        fetch(apiUrl)
            .then(response => response.json())
            .then(data => {
                const ctx = activityChartEl.getContext('2d');

                const currentUserIndex = data.users.indexOf(data.current_user_label);

                if (activityChart) {
                    activityChart.destroy();
                }

                activityChart = new Chart(ctx, {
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
                        scales: {
                            y: {
                                beginAtZero: true
                            }
                        }
                    }
                });
            })
            .catch(error => console.error('Error fetching activity data:', error));
    };

    const DashboardBtn = document.getElementById('DashboardBtn');
    const Dashboard = document.getElementById('Dashboard');
    const DashboardClose = document.getElementById('DashboardClose');

    if (DashboardBtn && Dashboard) {
        DashboardBtn.addEventListener('click', function () {
            Dashboard.classList.remove('hidden');
            fetchActivityData();
        });
    }

    if (DashboardClose && Dashboard) {
        DashboardClose.addEventListener('click', function () {
            Dashboard.classList.add('hidden');
        });
    }

});
