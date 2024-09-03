document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('update-profile-form');
    const messageContainer = document.getElementById('message-container');
    const profileUsernameHeader = document.getElementById('profileUsernameHeader');
    const profileUsername = document.getElementById('profileUsername');

    form.addEventListener('submit', function(event) {
        event.preventDefault();

        const formData = new FormData(form);
        const url = form.action;
        const method = form.method;

        fetch(url, {
            method: method,
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            messageContainer.innerHTML = '';

            if (data.success) {
                messageContainer.innerHTML = `<div class="alert alert-success">${data.message}</div>`;
                if (data.new_username) {
                    profileUsernameHeader.textContent = data.new_username;
                    profileUsername.innerHTML = `<strong>Аккаунт:</strong> ${data.new_username}`;
                }
                form.reset();
            } else {
                data.errors.forEach(error => {
                    messageContainer.innerHTML += `<div class="alert alert-danger">${error}</div>`;
                });
            }

            // Прокручиваем всю страницу вниз
            window.scrollTo(0, document.body.scrollHeight);
        })
        .catch(error => console.error('Ошибка:', error));
    });
});
