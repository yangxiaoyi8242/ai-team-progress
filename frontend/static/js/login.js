document.getElementById('loginForm').addEventListener('submit', function(e) {
    e.preventDefault();
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    
    // 发送登录请求
    fetch('/auth/login', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ username, password })
    })
    .then(response => response.json())
    .then(data => {
        if (data.code === 200) {
            // 登录成功，存储token并跳转
            localStorage.setItem('access_token', data.access_token);
            localStorage.setItem('user_role', data.role);
            localStorage.setItem('username', username);
            window.location.href = data.redirect;
        } else {
            // 登录失败，显示错误信息
            alert(data.message);
        }
    })
    .catch(error => {
        console.error('登录失败:', error);
        alert('登录失败，请稍后重试');
    });
});
