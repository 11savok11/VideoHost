// API Base URL
const API_URL = '/api';

// Check authentication on page load
document.addEventListener('DOMContentLoaded', function() {
    checkAuth();
});

// Check if user is authenticated
async function checkAuth() {
    const token = localStorage.getItem('token');
    
    if (token) {
        try {
            const response = await fetch(`${API_URL}/auth/me`, {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });
            
            if (response.ok) {
                const user = await response.json();
                showUserMenu(user);
            } else {
                showAuthButtons();
                localStorage.removeItem('token');
            }
        } catch (error) {
            console.error('Auth check failed:', error);
            showAuthButtons();
        }
    } else {
        showAuthButtons();
    }
}

function showAuthButtons() {
    document.getElementById('authButtons').style.display = 'flex';
    document.getElementById('userMenu').style.display = 'none';
}

function showUserMenu(user) {
    document.getElementById('authButtons').style.display = 'none';
    document.getElementById('userMenu').style.display = 'flex';
}

// Modal functions
function showModal(modalId) {
    document.getElementById(modalId).classList.add('show');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('show');
}

function showLoginModal() {
    showModal('loginModal');
}

function showRegisterModal() {
    showModal('registerModal');
}

function showUploadModal() {
    showModal('uploadModal');
}

// User dropdown
function toggleUserDropdown() {
    document.getElementById('userDropdown').classList.toggle('show');
}

// Close dropdown when clicking outside
document.addEventListener('click', function(event) {
    const dropdown = document.getElementById('userDropdown');
    const avatar = document.querySelector('.user-avatar');
    
    if (dropdown && avatar && !avatar.contains(event.target) && !dropdown.contains(event.target)) {
        dropdown.classList.remove('show');
    }
});

// Login
async function login(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    const data = {
        username: formData.get('username'),
        password: formData.get('password')
    };
    
    const errorDiv = document.getElementById('loginError');
    errorDiv.classList.remove('show');
    
    try {
        const response = await fetch(`${API_URL}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            localStorage.setItem('token', result.token);
            closeModal('loginModal');
            form.reset();
            checkAuth();
            showNotification('Вы успешно вошли!', 'success');
        } else {
            errorDiv.textContent = result.error.message;
            errorDiv.classList.add('show');
        }
    } catch (error) {
        console.error('Login error:', error);
        errorDiv.textContent = 'Ошибка подключения к серверу';
        errorDiv.classList.add('show');
    }
}

// Register
async function register(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    const data = {
        username: formData.get('username'),
        email: formData.get('email'),
        password: formData.get('password')
    };
    
    const errorDiv = document.getElementById('registerError');
    errorDiv.classList.remove('show');
    
    try {
        const response = await fetch(`${API_URL}/auth/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            closeModal('registerModal');
            form.reset();
            showNotification('Регистрация успешна! Теперь войдите в систему.', 'success');
            showLoginModal();
        } else {
            errorDiv.textContent = result.error.message;
            errorDiv.classList.add('show');
        }
    } catch (error) {
        console.error('Register error:', error);
        errorDiv.textContent = 'Ошибка подключения к серверу';
        errorDiv.classList.add('show');
    }
}

// Logout
async function logout() {
    const token = localStorage.getItem('token');
    
    if (token) {
        try {
            await fetch(`${API_URL}/auth/logout`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });
        } catch (error) {
            console.error('Logout error:', error);
        }
    }
    
    localStorage.removeItem('token');
    checkAuth();
    showNotification('Вы вышли из системы', 'info');
    
    // Reload page to reset state
    setTimeout(() => {
        window.location.reload();
    }, 1000);
}

// Upload video
async function uploadVideo(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    
    const token = localStorage.getItem('token');
    if (!token) {
        showNotification('Необходимо войти в систему', 'error');
        return;
    }
    
    const errorDiv = document.getElementById('uploadError');
    const progressDiv = document.getElementById('uploadProgress');
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');
    
    errorDiv.classList.remove('show');
    progressDiv.style.display = 'block';
    
    try {
        const xhr = new XMLHttpRequest();
        
        // Progress tracking
        xhr.upload.addEventListener('progress', function(e) {
            if (e.lengthComputable) {
                const percentComplete = (e.loaded / e.total) * 100;
                progressFill.style.width = percentComplete + '%';
                progressText.textContent = `Загрузка: ${Math.round(percentComplete)}%`;
            }
        });
        
        // Response handling
        xhr.addEventListener('load', function() {
            if (xhr.status === 201) {
                closeModal('uploadModal');
                form.reset();
                progressDiv.style.display = 'none';
                progressFill.style.width = '0%';
                showNotification('Видео успешно загружено!', 'success');
                
                // Reload page after 1 second to show new video
                setTimeout(() => {
                    window.location.reload();
                }, 1000);
            } else {
                const result = JSON.parse(xhr.responseText);
                errorDiv.textContent = result.error ? result.error.message : 'Ошибка загрузки';
                errorDiv.classList.add('show');
                progressDiv.style.display = 'none';
            }
        });
        
        xhr.addEventListener('error', function() {
            errorDiv.textContent = 'Ошибка подключения к серверу';
            errorDiv.classList.add('show');
            progressDiv.style.display = 'none';
        });
        
        xhr.open('POST', `${API_URL}/videos`);
        xhr.setRequestHeader('Authorization', `Bearer ${token}`);
        xhr.send(formData);
        
    } catch (error) {
        console.error('Upload error:', error);
        errorDiv.textContent = 'Ошибка загрузки видео';
        errorDiv.classList.add('show');
        progressDiv.style.display = 'none';
    }
}

// Handle video file selection to get duration
function handleVideoSelect(input) {
    const file = input.files[0];
    if (file) {
        const video = document.createElement('video');
        video.preload = 'metadata';
        
        video.onloadedmetadata = function() {
            window.URL.revokeObjectURL(video.src);
            const duration = Math.floor(video.duration);
            document.getElementById('videoDuration').value = duration || 60;
        };
        
        video.src = URL.createObjectURL(file);
    }
}

// Show my channel
async function showMyChannel() {
    const token = localStorage.getItem('token');
    
    if (!token) {
        showNotification('Необходимо войти в систему', 'error');
        return;
    }
    
    try {
        // Get current user
        const userResponse = await fetch(`${API_URL}/auth/me`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        
        if (!userResponse.ok) {
            showNotification('Ошибка авторизации', 'error');
            return;
        }
        
        const user = await userResponse.json();
        console.log('Current user:', user);
        console.log('User ID:', user.id, 'Type:', typeof user.id);
        
        // Get all channels
        const channelsResponse = await fetch(`${API_URL}/channels`);
        if (!channelsResponse.ok) {
            showNotification('Ошибка загрузки каналов', 'error');
            return;
        }
        
        const channels = await channelsResponse.json();
        console.log('All channels:', channels);
        
        // Find user's channel
        let myChannel = null;
        for (let channel of channels) {
            console.log(`Checking channel ${channel.id}: author_id=${channel.author_id} (type: ${typeof channel.author_id}) vs user.id=${user.id} (type: ${typeof user.id})`);
            if (channel.author_id === user.id || parseInt(channel.author_id) === parseInt(user.id)) {
                myChannel = channel;
                console.log('Found my channel:', myChannel);
                break;
            }
        }
        
        if (myChannel) {
            // Redirect to channel page
            window.location.href = `/channel/${myChannel.id}`;
        } else {
            console.log('No channel found for user');
            // Create channel
            const channelName = prompt('У вас еще нет канала. Введите название канала:');
            if (channelName && channelName.trim()) {
                await createUserChannel(channelName.trim());
            }
        }
    } catch (error) {
        console.error('Error:', error);
        showNotification('Ошибка загрузки канала', 'error');
    }
}

// Create channel
async function createUserChannel(name) {
    const token = localStorage.getItem('token');
    
    try {
        const response = await fetch(`${API_URL}/channels`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({
                name: name,
                description: 'Мой канал'
            })
        });
        
        if (response.ok) {
            const channel = await response.json();
            showNotification('Канал успешно создан!', 'success');
            // Redirect to channel page
            setTimeout(() => {
                window.location.href = `/channel/${channel.id}`;
            }, 1000);
        } else {
            const result = await response.json();
            showNotification(result.error.message, 'error');
        }
    } catch (error) {
        console.error('Error creating channel:', error);
        showNotification('Ошибка создания канала', 'error');
    }
}

// Show subscriptions
async function showSubscriptions() {
    const token = localStorage.getItem('token');
    
    if (!token) {
        showNotification('Необходимо войти в систему', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_URL}/subscriptions/my`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        
        if (response.ok) {
            const subscriptions = await response.json();
            
            if (subscriptions.length === 0) {
                showNotification('У вас пока нет подписок', 'info');
            } else {
                // For now, show first subscription's channel
                window.location.href = `/channel/${subscriptions[0].channel_id}`;
            }
        } else {
            showNotification('Ошибка загрузки подписок', 'error');
        }
    } catch (error) {
        console.error('Error:', error);
        showNotification('Ошибка загрузки подписок', 'error');
    }
}

// Notification system
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
        <span>${message}</span>
    `;
    
    // Add styles if not already added
    if (!document.getElementById('notification-styles')) {
        const style = document.createElement('style');
        style.id = 'notification-styles';
        style.textContent = `
            .notification {
                position: fixed;
                top: 80px;
                right: 20px;
                padding: 15px 20px;
                background-color: var(--card-bg);
                border-radius: 8px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.5);
                display: flex;
                align-items: center;
                gap: 10px;
                z-index: 3000;
                animation: slideInRight 0.3s;
            }
            
            @keyframes slideInRight {
                from {
                    transform: translateX(400px);
                    opacity: 0;
                }
                to {
                    transform: translateX(0);
                    opacity: 1;
                }
            }
            
            .notification-success {
                border-left: 4px solid #4caf50;
            }
            
            .notification-error {
                border-left: 4px solid var(--primary-color);
            }
            
            .notification-info {
                border-left: 4px solid #2196f3;
            }
            
            .notification i {
                font-size: 20px;
            }
            
            .notification-success i {
                color: #4caf50;
            }
            
            .notification-error i {
                color: var(--primary-color);
            }
            
            .notification-info i {
                color: #2196f3;
            }
        `;
        document.head.appendChild(style);
    }
    
    document.body.appendChild(notification);
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideInRight 0.3s reverse';
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}

// Close modals on escape key
document.addEventListener('keydown', function(event) {
    if (event.key === 'Escape') {
        document.querySelectorAll('.modal.show').forEach(modal => {
            modal.classList.remove('show');
        });
    }
});

// Close modals when clicking outside
document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('click', function(event) {
        if (event.target === modal) {
            modal.classList.remove('show');
        }
    });
});
