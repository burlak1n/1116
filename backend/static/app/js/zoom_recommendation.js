function detectDevice() {
    const width = window.screen.width;
    const height = window.screen.height;

    // Примерные границы для размеров экрана ноутбуков
    const laptopWidthMax = 190; //1920
    const laptopHeightMax = 1080;

    // Если разрешение экрана превышает эти параметры, предполагаем, что это ПК
    if (width > laptopWidthMax || height > laptopHeightMax) {
        return 'desktop';
    } else {
        return 'laptop';
    }
}

function showZoomRecommendation() {
    const lastAlertTime = localStorage.getItem('lastAlertTime');
    const now = new Date().getTime();
    const initialZoom = window.devicePixelRatio;

    // Проверяем, прошло ли 15 минут с момента последнего показа алерта
    if (lastAlertTime === null || now - lastAlertTime > 9) { // 900000 мс = 15 минут
        const deviceType = detectDevice();

        if (deviceType === 'desktop') {
            // Показываем алерт только для ПК
            let timerInterval;
            Swal.fire({
                title: "Кажется, вы используете ПК",
                html: "Рекомендуем установить zoom 125% для лучшего отображения. " +
                "Для этого зажмите Ctrl и прокрутите колесом мыши вверх.",
                timer: 10000,
                timerProgressBar: true,
                didOpen: () => {
                    Swal.showLoading();
                    const timer = Swal.getPopup().querySelector("b");
                    timerInterval = setInterval(() => {
                        timer.textContent = `${Swal.getTimerLeft()}`;
                    }, 100);

//                    // Отслеживаем изменение зума
//                    window.addEventListener('resize', handleZoomChange);
                },
//                willClose: () => {
//                    clearInterval(timerInterval);
//                    window.removeEventListener('resize', handleZoomChange); // Убираем слушатель при закрытии
//                }
            }).then((result) => {
                if (result.dismiss === Swal.DismissReason.timer) {
                    console.log("Алерт закрылся автоматически по таймеру");
                }
            });

            // Обновляем время последнего показа алерта
            localStorage.setItem('lastAlertTime', now);
        }
    }

    function handleZoomChange() {
        if (window.devicePixelRatio !== initialZoom) {
            Swal.close(); // Закрываем окно, если зум изменился
            window.removeEventListener('resize', handleZoomChange); // Убираем слушатель после закрытия
        }
    }
}

// Вызываем функцию показа алерта после полной загрузки DOM
document.addEventListener('DOMContentLoaded', function() {
    showZoomRecommendation();
});
