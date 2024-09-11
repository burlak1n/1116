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

    if (noShowAlert || (lastAlertTime !== null && now - lastAlertTime < 9)) { // 15 минут
        return;
    }

    const deviceType = detectDevice();

    if (deviceType === 'desktop') {
        Swal.fire({
            title: "Кажется, вы используете ПК",
            html: `
                Рекомендуем установить zoom 125% для лучшего отображения.
                Для этого зажмите Ctrl и прокрутите колесом мыши вверх.<br><br>
                <button id="noShowAlertBtn" class="w-60 rounded-lg bg-button py-[.6rem] font-semibold text-white shadow-[0_2px_6px_0px_rgba(58,129,235,0.7)] hover:bg-hoverButton">Больше не показывать</button>
                <div id="focusCatcher" tabindex="-1"></div>
            `,
            timer: 10000,
            timerProgressBar: true,
            showConfirmButton: false,
            focusConfirm: false,
            didOpen: () => {
                // Перенаправляем фокус на скрытый элемент
                const focusCatcher = document.getElementById('focusCatcher');
                if (focusCatcher) {
                    focusCatcher.focus();
                }

                // Обработчик для кнопки "Больше не показывать"
                const noShowAlertBtn = document.getElementById('noShowAlertBtn');
                if (noShowAlertBtn) {
                    noShowAlertBtn.addEventListener('click', () => {
                        sessionStorage.setItem('noShowAlert', true);
                        Swal.close();
                    });
                }
            }
        });

        localStorage.setItem('lastAlertTime', now);
    }
}

document.addEventListener('DOMContentLoaded', function() {
    showZoomRecommendation();
});
