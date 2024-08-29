document.addEventListener('DOMContentLoaded', function() {
    const continueExpPlanningUrl = document.getElementById('startExperimentForm').getAttribute('data-continue-url');
    console.log("Continue Exp Planning URL:", continueExpPlanningUrl); // Проверяем значение

    document.querySelectorAll('[id^="confirmButton"]').forEach(button => {
        button.addEventListener('click', function(event) {
            event.preventDefault(); // Предотвращаем стандартное поведение кнопки

            const value = this.getAttribute('data-value');
            document.getElementById('variantType').value = value;

            if (continueExpPlanningUrl && continueExpPlanningUrl.trim() !== "None") {
                // Если URL есть и не пустой, показываем confirm окно
                Swal.fire({
                    title: 'Внимание',
                    text: 'Ваши данные с текущего планирования эксперимента не сохранятся. ' +
                          'В случае контрольного режима, каждая повторная попытка предусматривает штраф в 20% от итоговой суммы баллов.',
                    icon: 'warning',
                    customClass: {
                        confirmButton: 'w-40 rounded-lg bg-button py-[.6rem] font-semibold text-white shadow-[0_2px_6px_0px_rgba(58,129,235,0.7)] hover:bg-hoverButton',
                        cancelButton: 'flex w-40 justify-center rounded-lg bg-white-button py-[.6rem] font-semibold text-[#5f6368] shadow-md',
                        container: 'my-custom-modal',
                    },
                    showCancelButton: true,
                    confirmButtonText: 'ОК',
                    cancelButtonText: 'Отмена',
                    reverseButtons: true
                }).then((result) => {
                    if (result.isConfirmed) {
                        document.getElementById('startExperimentForm').submit();
                    } else {
                        console.log('Пользователь отменил переход.');
                    }
                });
            } else {
                // Если URL нет или пустой, просто отправляем форму
                document.getElementById('startExperimentForm').submit();
            }
        });
    });
});
