// Chronos PWA JavaScript

// Register service worker for offline capability
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/static/sw.js')
            .then(reg => console.log('SW registered'))
            .catch(err => console.log('SW registration failed:', err));
    });
}

// Utility function for showing status messages
function showStatus(message, type) {
    const el = document.getElementById('status');
    if (el) {
        el.className = `status ${type}`;
        el.textContent = message;
        if (type === 'success') {
            setTimeout(() => { el.className = 'status hidden'; }, 3000);
        }
    }
}
