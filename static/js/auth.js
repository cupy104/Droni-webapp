/**
 * auth.js - Gestione autenticazione e API wrapper
 */

// API Wrapper function
async function api(endpoint, options = {}) {
    const defaultOptions = {
        credentials: 'include'
    };
    
    const response = await fetch(endpoint, { ...defaultOptions, ...options });
    return response;
}

// Aggiorna info utente nella navbar
async function updateUserInfo() {
    try {
        const response = await api('/api/auth/me');
        const data = await response.json();
        
        if (response.ok) {
            // Utente loggato
            document.getElementById('userName').textContent = data.name;
            document.getElementById('userInfo').style.display = 'block';
            document.getElementById('logoutBtn').style.display = 'block';
            document.getElementById('loginLink').style.display = 'none';
            document.getElementById('registerLink').style.display = 'none';
        } else {
            // Non loggato
            document.getElementById('userInfo').style.display = 'none';
            document.getElementById('logoutBtn').style.display = 'none';
            document.getElementById('loginLink').style.display = 'block';
            document.getElementById('registerLink').style.display = 'block';
        }
    } catch (error) {
        console.error('Errore aggiornamento user info:', error);
    }
}

// Logout
async function logoutUser() {
    try {
        const response = await api('/api/auth/logout', { method: 'POST' });
        
        if (response.ok) {
            showAlert('Logout effettuato', 'success');
            setTimeout(() => {
                window.location.href = '/';
            }, 1000);
        } else {
            showAlert('Errore logout', 'danger');
        }
    } catch (error) {
        showAlert('Errore di connessione', 'danger');
    }
}

// Mostra alert
function showAlert(message, type = 'info') {
    const container = document.getElementById('alertContainer');
    const alertId = 'alert-' + Date.now();
    
    const alertHtml = `
        <div id="${alertId}" class="alert alert-${type} alert-dismissible fade show" role="alert" style="margin: 1rem;">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', alertHtml);
    
    // Auto-rimuovi dopo 5 secondi
    setTimeout(() => {
        const elem = document.getElementById(alertId);
        if (elem) {
            elem.remove();
        }
    }, 5000);
}