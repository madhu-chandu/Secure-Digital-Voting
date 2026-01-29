document.getElementById('adminLoginForm').addEventListener('submit', function(event) {
    event.preventDefault();
    const password = document.getElementById('password').value;

    fetch('/admin_login', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ password: password }),
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.href = '/admin_menu';
        } else {
            document.getElementById('error-message').textContent = 'Incorrect password!';
        }
    })
    .catch(error => console.error('Error:', error));
});