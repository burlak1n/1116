function detectDevice() {
    const width = window.screen.width;
    const height = window.screen.height;
    console.log(width);
    console.log(height);

    // Примерные границы для размеров экрана ноутбуков
    const laptopWidthMax = 1920;
    const laptopHeightMax = 1080;

    if (width >= laptopWidthMax || height >= laptopHeightMax) {
        return 'desktop';
    } else {
        return 'laptop';
    }
}

function showZoomRecommendation() {
    const lastAlertTime = localStorage.getItem('lastAlertTime');
    const noShowAlert = sessionStorage.getItem('noShowAlert');
    console.log('noShowAlert', noShowAlert);
    const now = new Date().getTime();

    if (noShowAlert || (lastAlertTime !== null && now - lastAlertTime < 9)) { // можно указать 900000 мс для 15 минут
        return;
    }

    const deviceType = detectDevice();

    if (deviceType === 'desktop') {
        let timerInterval;
        Swal.fire({
            title: "Кажется, вы используете ПК",
            html: `
                Рекомендуем установить zoom 125% для лучшего отображения.
                Для этого зажмите Ctrl и прокрутите колесом мыши вверх.<br><br>
                <button id="noShowAlertBtn" class="w-60 rounded-lg bg-button py-[.6rem] font-semibold text-white shadow-[0_2px_6px_0px_rgba(58,129,235,0.7)] hover:bg-hoverButton">Больше не показывать</button>
            `,
            timer: 10000,
            timerProgressBar: true,
            didOpen: () => {
                Swal.showLoading();
                const timer = Swal.getPopup().querySelector("b");
                timerInterval = setInterval(() => {
                    timer.textContent = `${Swal.getTimerLeft()}`;
                }, 100);

                // Обработчик для кнопки "Больше не показывать"
                const noShowAlertBtn = document.getElementById('noShowAlertBtn');
                if (noShowAlertBtn) {
                    noShowAlertBtn.addEventListener('click', () => {
                        sessionStorage.setItem('noShowAlert', true);
                        Swal.close();
                    });
                }
            },
        }).then((result) => {
            if (result.dismiss === Swal.DismissReason.timer) {
                console.log("Алерт закрылся автоматически по таймеру");
            }
        });

        localStorage.setItem('lastAlertTime', now);
    }
}

document.addEventListener('DOMContentLoaded', function() {
    showZoomRecommendation();
});
