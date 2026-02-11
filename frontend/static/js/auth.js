/**
 * 认证相关功能
 * 处理token的存储、获取和添加到请求头部
 */

// 获取token
function getToken() {
    return localStorage.getItem('access_token');
}

// 检查是否已登录
function isLoggedIn() {
    return getToken() !== null;
}

// 退出登录
function logout() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_role');
    localStorage.removeItem('username');
    window.location.href = '/auth/login';
}

// 添加Authorization头部到fetch请求
function fetchWithAuth(url, options = {}) {
    const token = getToken();
    
    // 如果没有token，跳转到登录页面
    if (!token) {
        window.location.href = '/auth/login';
        return Promise.reject(new Error('No token found'));
    }
    
    // 设置默认选项
    options.headers = options.headers || {};
    
    // 添加Authorization头部
    options.headers['Authorization'] = `Bearer ${token}`;
    
    // 发送请求
    return fetch(url, options);
}

// 初始化认证检查
function initAuth() {
    // 检查是否已登录
    if (!isLoggedIn()) {
        window.location.href = '/auth/login';
        return;
    }
    
    // 为所有导航链接添加点击事件，确保token存在
    document.querySelectorAll('a[href^="/admin"]').forEach(link => {
        link.addEventListener('click', function(e) {
            if (!isLoggedIn()) {
                e.preventDefault();
                window.location.href = '/auth/login';
            }
        });
    });
}

// 导出函数
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        getToken,
        isLoggedIn,
        logout,
        fetchWithAuth,
        initAuth
    };
}
