document.addEventListener("DOMContentLoaded", function() {
    document.getElementById('start-test-btn').addEventListener('click', function() {
        var csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');
        var url = this.getAttribute('data-url');
        var redirectUrl = this.getAttribute('data-redirect-url');
        var xhr = new XMLHttpRequest();
        xhr.open('POST', url, true);
        xhr.setRequestHeader('Content-Type', 'application/x-www-form-urlencoded');
        xhr.setRequestHeader('X-CSRFToken', csrfToken);

        xhr.onreadystatechange = function() {
            if (xhr.readyState === XMLHttpRequest.DONE) {
                var status = xhr.status;
                if (status === 0 || (status >= 200 && status < 400)) {
                    alert('Тест начат успешно!');
                    window.location.href = redirectUrl;
                } else {
                    alert('Произошла ошибка при попытке начать тест.');
                }
            }
        };
        xhr.send('stage=1');
    });
});
