/**
 * Teleperformance Scheduling Optimization - Application JavaScript
 * Common utilities and functions for the web application
 */

// Application namespace
const TPScheduling = {
    // Configuration
    config: {
        apiBaseUrl: '/api',
        uploadMaxSize: 16 * 1024 * 1024, // 16MB
        allowedFileTypes: ['csv', 'json']
    },

    // Utility functions
    utils: {
        /**
         * Show a toast notification
         */
        showToast: function(message, type = 'info') {
            const toastContainer = document.getElementById('toast-container') || this.createToastContainer();
            const toast = this.createToast(message, type);
            toastContainer.appendChild(toast);
            
            // Auto-remove after 5 seconds
            setTimeout(() => {
                if (toast.parentNode) {
                    toast.parentNode.removeChild(toast);
                }
            }, 5000);
        },

        /**
         * Create toast container if it doesn't exist
         */
        createToastContainer: function() {
            const container = document.createElement('div');
            container.id = 'toast-container';
            container.className = 'position-fixed top-0 end-0 p-3';
            container.style.zIndex = '1055';
            document.body.appendChild(container);
            return container;
        },

        /**
         * Create a toast element
         */
        createToast: function(message, type) {
            const toast = document.createElement('div');
            toast.className = `toast align-items-center text-white bg-${type} border-0`;
            toast.setAttribute('role', 'alert');
            toast.innerHTML = `
                <div class="d-flex">
                    <div class="toast-body">${message}</div>
                    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
                </div>
            `;
            
            // Initialize Bootstrap toast
            const bsToast = new bootstrap.Toast(toast);
            bsToast.show();
            
            return toast;
        },

        /**
         * Format file size in human readable format
         */
        formatFileSize: function(bytes) {
            if (bytes === 0) return '0 Bytes';
            const k = 1024;
            const sizes = ['Bytes', 'KB', 'MB', 'GB'];
            const i = Math.floor(Math.log(bytes) / Math.log(k));
            return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
        },

        /**
         * Format date in user-friendly format
         */
        formatDate: function(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
        },

        /**
         * Validate file type
         */
        isValidFileType: function(filename) {
            const extension = filename.split('.').pop().toLowerCase();
            return this.config.allowedFileTypes.includes(extension);
        },

        /**
         * Show loading spinner
         */
        showLoading: function(element) {
            const spinner = document.createElement('div');
            spinner.className = 'spinner-tp';
            spinner.id = 'loading-spinner';
            element.appendChild(spinner);
        },

        /**
         * Hide loading spinner
         */
        hideLoading: function() {
            const spinner = document.getElementById('loading-spinner');
            if (spinner) {
                spinner.remove();
            }
        },

        /**
         * Make API request with error handling
         */
        apiRequest: async function(url, options = {}) {
            try {
                const response = await fetch(url, {
                    headers: {
                        'Content-Type': 'application/json',
                        ...options.headers
                    },
                    ...options
                });

                const data = await response.json();
                
                if (!response.ok) {
                    throw new Error(data.error || 'Request failed');
                }

                return data;
            } catch (error) {
                console.error('API Request failed:', error);
                this.showToast(error.message, 'danger');
                throw error;
            }
        }
    },

    // File upload functionality
    fileUpload: {
        /**
         * Initialize drag and drop functionality
         */
        initDragAndDrop: function(dropZone, fileInput) {
            if (!dropZone || !fileInput) return;

            // Prevent default drag behaviors
            ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
                dropZone.addEventListener(eventName, this.preventDefaults, false);
                document.body.addEventListener(eventName, this.preventDefaults, false);
            });

            // Highlight drop zone when item is dragged over it
            ['dragenter', 'dragover'].forEach(eventName => {
                dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
            });

            ['dragleave', 'drop'].forEach(eventName => {
                dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
            });

            // Handle dropped files
            dropZone.addEventListener('drop', (e) => {
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    fileInput.files = files;
                    this.handleFileSelect(files[0]);
                }
            }, false);
        },

        /**
         * Prevent default drag behaviors
         */
        preventDefaults: function(e) {
            e.preventDefault();
            e.stopPropagation();
        },

        /**
         * Handle file selection
         */
        handleFileSelect: function(file) {
            if (!file) return;

            // Validate file type
            if (!TPScheduling.utils.isValidFileType(file.name)) {
                TPScheduling.utils.showToast('Invalid file type. Please upload a CSV or JSON file.', 'danger');
                return;
            }

            // Validate file size
            if (file.size > TPScheduling.config.uploadMaxSize) {
                TPScheduling.utils.showToast('File too large. Maximum size is 16MB.', 'danger');
                return;
            }

            // Show file info
            const fileInfo = document.getElementById('file-info');
            if (fileInfo) {
                fileInfo.innerHTML = `
                    <div class="alert alert-info">
                        <strong>Selected file:</strong> ${file.name}<br>
                        <strong>Size:</strong> ${TPScheduling.utils.formatFileSize(file.size)}<br>
                        <strong>Type:</strong> ${file.type || 'Unknown'}
                    </div>
                `;
            }
        }
    },

    // Chart utilities
    charts: {
        /**
         * Create a simple line chart
         */
        createLineChart: function(canvasId, data, options = {}) {
            const ctx = document.getElementById(canvasId);
            if (!ctx) return null;

            return new Chart(ctx, {
                type: 'line',
                data: data,
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'top',
                        },
                        title: {
                            display: true,
                            text: options.title || 'Chart'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    },
                    ...options
                }
            });
        },

        /**
         * Create a bar chart
         */
        createBarChart: function(canvasId, data, options = {}) {
            const ctx = document.getElementById(canvasId);
            if (!ctx) return null;

            return new Chart(ctx, {
                type: 'bar',
                data: data,
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'top',
                        },
                        title: {
                            display: true,
                            text: options.title || 'Chart'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    },
                    ...options
                }
            });
        }
    },

    // Session management
    session: {
        /**
         * Clear session data
         */
        clear: async function() {
            try {
                await TPScheduling.utils.apiRequest('/api/clear_session', {
                    method: 'POST'
                });
                TPScheduling.utils.showToast('Session cleared successfully', 'success');
                // Optionally reload the page
                setTimeout(() => window.location.reload(), 1000);
            } catch (error) {
                TPScheduling.utils.showToast('Failed to clear session', 'danger');
            }
        }
    }
};

// Initialize application when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Add fade-in animation to main content
    const mainContent = document.querySelector('main, .container-fluid');
    if (mainContent) {
        mainContent.classList.add('fade-in');
    }
});

// Export for global use
window.TPScheduling = TPScheduling;