/**
 * Main JavaScript file for contract management application
 */

// CSRF token handling for AJAX requests
function getCSRFToken() {
    const token = document.querySelector('[name=csrfmiddlewaretoken]');
    return token ? token.value : '';
}

// Configure AJAX defaults
if (typeof fetch !== 'undefined') {
    const originalFetch = window.fetch;
    window.fetch = function(...args) {
        if (args[1] && args[1].method && args[1].method.toUpperCase() !== 'GET') {
            args[1].headers = {
                ...args[1].headers,
                'X-CSRFToken': getCSRFToken()
            };
        }
        return originalFetch.apply(this, args);
    };
}

// Toast notification system
class ToastNotification {
    constructor() {
        this.container = document.createElement('div');
        this.container.className = 'toast-container';
        document.body.appendChild(this.container);
    }

    show(message, type = 'info', duration = 3000) {
        const toast = document.createElement('div');
        toast.className = `alert alert-${type} alert-dismissible fade show`;
        toast.setAttribute('role', 'alert');

        toast.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        this.container.appendChild(toast);

        // Auto-dismiss
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, duration);

        return toast;
    }

    success(message) {
        return this.show(message, 'success');
    }

    error(message) {
        return this.show(message, 'danger', 5000);
    }

    warning(message) {
        return this.show(message, 'warning', 4000);
    }

    info(message) {
        return this.show(message, 'info');
    }
}

// Initialize toast notifications
const toast = new ToastNotification();

// Loading overlay management
class LoadingOverlay {
    constructor() {
        this.overlay = null;
    }

    show(message = 'Loading...') {
        if (this.overlay) return;

        this.overlay = document.createElement('div');
        this.overlay.className = 'loading-overlay';
        this.overlay.innerHTML = `
            <div class="text-center">
                <div class="spinner-border text-light" style="width: 3rem; height: 3rem;"></div>
                <p class="text-light mt-3">${message}</p>
            </div>
        `;

        document.body.appendChild(this.overlay);
    }

    hide() {
        if (this.overlay) {
            this.overlay.remove();
            this.overlay = null;
        }
    }
}

const loadingOverlay = new LoadingOverlay();

// Error handler for AJAX requests
async function handleResponse(response) {
    if (!response.ok) {
        const error = await response.json().catch(() => ({ error: 'Network error' }));
        throw new Error(error.error || `HTTP error! status: ${response.status}`);
    }
    return response.json();
}

// Format date utility
function formatDate(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins} minute${diffMins > 1 ? 's' : ''} ago`;

    const diffHours = Math.floor(diffMins / 60);
    if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;

    const diffDays = Math.floor(diffHours / 24);
    if (diffDays < 7) return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;

    return date.toLocaleDateString();
}

// Confirmation dialog
function confirmAction(message, title = 'Confirm Action') {
    return new Promise((resolve) => {
        const modal = document.createElement('div');
        modal.innerHTML = `
            <div class="modal fade" tabindex="-1">
                <div class="modal-dialog">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">${title}</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <p>${message}</p>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                            <button type="button" class="btn btn-primary" id="confirmBtn">Confirm</button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        document.body.appendChild(modal);
        const modalEl = modal.querySelector('.modal');
        const bsModal = new bootstrap.Modal(modalEl);

        modal.querySelector('#confirmBtn').addEventListener('click', () => {
            resolve(true);
            bsModal.hide();
        });

        modalEl.addEventListener('hidden.bs.modal', () => {
            modal.remove();
            resolve(false);
        });

        bsModal.show();
    });
}

// Auto-save form data
class FormAutoSave {
    constructor(formId, storageKey) {
        this.form = document.getElementById(formId);
        this.storageKey = storageKey;

        if (this.form) {
            this.loadSavedData();
            this.attachListeners();
        }
    }

    attachListeners() {
        this.form.addEventListener('input', () => this.saveData());
    }

    saveData() {
        const formData = new FormData(this.form);
        const data = {};

        for (let [key, value] of formData.entries()) {
            if (key !== 'csrfmiddlewaretoken') {
                data[key] = value;
            }
        }

        localStorage.setItem(this.storageKey, JSON.stringify(data));
    }

    loadSavedData() {
        const savedData = localStorage.getItem(this.storageKey);
        if (savedData) {
            const data = JSON.parse(savedData);

            for (let [key, value] of Object.entries(data)) {
                const field = this.form.elements[key];
                if (field && field.type !== 'file') {
                    field.value = value;
                }
            }
        }
    }

    clearSavedData() {
        localStorage.removeItem(this.storageKey);
    }
}

// Initialize common functionality
document.addEventListener('DOMContentLoaded', function() {
    // Enable tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-hide alerts after 5 seconds
    document.querySelectorAll('.alert.alert-dismissible').forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Add confirmation to delete buttons
    document.querySelectorAll('.btn-danger[href*="delete"]').forEach(btn => {
        btn.addEventListener('click', async function(e) {
            e.preventDefault();
            const confirmed = await confirmAction('Are you sure you want to delete this item?', 'Confirm Deletion');
            if (confirmed) {
                window.location.href = this.href;
            }
        });
    });

    // Mobile sidebar toggle
    const sidebarToggle = document.createElement('button');
    sidebarToggle.className = 'btn btn-primary d-lg-none position-fixed';
    sidebarToggle.style.cssText = 'top: 10px; left: 10px; z-index: 1001;';
    sidebarToggle.innerHTML = '<i class="bi bi-list"></i>';

    sidebarToggle.addEventListener('click', () => {
        document.querySelector('.sidebar').classList.toggle('show');
    });

    if (window.innerWidth < 992) {
        document.body.appendChild(sidebarToggle);
    }
});

// Export utilities for use in other scripts
window.contractUtils = {
    toast,
    loadingOverlay,
    handleResponse,
    formatDate,
    confirmAction,
    FormAutoSave,
    getCSRFToken
};