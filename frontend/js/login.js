/* Логика страницы входа в систему. */

document.addEventListener('DOMContentLoaded', () => {
    // Если пользователь уже залогинен — отправляем сразу в dashboard
    if (API.getToken()) {
        location.href = '/app';
        return;
    }

    const form = document.getElementById('login-form');
    const errorBox = document.getElementById('login-error');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        errorBox.hidden = true;

        const data = new FormData(form);
        try {
            const response = await API.login(
                data.get('login').trim(),
                data.get('password')
            );
            API.setToken(response.access_token, response.user);
            location.href = '/app';
        } catch (err) {
            errorBox.textContent = err.message || 'Не удалось войти в систему';
            errorBox.hidden = false;
        }
    });
});
