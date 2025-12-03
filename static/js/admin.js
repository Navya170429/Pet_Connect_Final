/**
 * Pet Connect Admin Panel JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {





    // Auto-hide flash messages after 5 seconds
    setTimeout(function() {
        const flashMessages = document.querySelectorAll('.alert');
        flashMessages.forEach(function(message) {
            const closeButton = message.querySelector('.btn-close');
            if (closeButton) {
                closeButton.click();
            }
        });
    }, 5000);
    
    // Confirm dangerous actions
    const dangerousButtons = document.querySelectorAll('.btn-danger:not([data-bs-toggle="modal"])');
    dangerousButtons.forEach(function(button) {
        button.addEventListener('click', function(e) {
            if (!confirm('Are you sure you want to perform this action? It cannot be undone.')) {
                e.preventDefault();
            }
        });
    });
    
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    if (tooltipTriggerList.length > 0) {
        tooltipTriggerList.map(function(tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }
    
    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    if (popoverTriggerList.length > 0) {
        popoverTriggerList.map(function(popoverTriggerEl) {
            return new bootstrap.Popover(popoverTriggerEl);
        });
    }
    
    // Form validation
    const forms = document.querySelectorAll('.needs-validation');
    if (forms.length > 0) {
        Array.from(forms).forEach(function(form) {
            form.addEventListener('submit', function(event) {
                if (!form.checkValidity()) {
                    event.preventDefault();
                    event.stopPropagation();
                }
                form.classList.add('was-validated');
            }, false);
        });
    }
    
    // Password match validation
    const passwordFields = document.querySelectorAll('input[type="password"][id$="password"]');
    passwordFields.forEach(function(field) {
        const form = field.closest('form');
        if (form) {
            const confirmField = form.querySelector('input[type="password"][id$="confirm_password"]');
            if (confirmField) {
                confirmField.addEventListener('input', function() {
                    if (field.value !== confirmField.value) {
                        confirmField.setCustomValidity('Passwords do not match');
                    } else {
                        confirmField.setCustomValidity('');
                    }
                });
                
                field.addEventListener('input', function() {
                    if (field.value !== confirmField.value) {
                        confirmField.setCustomValidity('Passwords do not match');
                    } else {
                        confirmField.setCustomValidity('');
                    }
                });
            }
        }
    });
    
    // Toggle password visibility
    const passwordToggles = document.querySelectorAll('.password-toggle');
    passwordToggles.forEach(function(toggle) {
        toggle.addEventListener('click', function() {
            const passwordField = document.querySelector(toggle.dataset.target);
            if (passwordField) {
                if (passwordField.type === 'password') {
                    passwordField.type = 'text';
                    toggle.innerHTML = '<i class="bi bi-eye-slash"></i>';
                } else {
                    passwordField.type = 'password';
                    toggle.innerHTML = '<i class="bi bi-eye"></i>';
                }
            }
        });
    });
    
    // Print functionality
    const printButtons = document.querySelectorAll('.btn-print');
    printButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            window.print();
        });
    });
    
    // Handle image uploads and preview
    const imageInputs = document.querySelectorAll('input[type="file"][accept*="image"]');
    imageInputs.forEach(function(input) {
        input.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const reader = new FileReader();
                const previewId = this.dataset.preview;
                const previewElement = document.getElementById(previewId);
                
                if (previewElement) {
                    reader.onload = function(e) {
                        previewElement.src = e.target.result;
                    };
                    reader.readAsDataURL(file);
                }
            }
        });
    });
    
    // CSV export functionality
    const exportButtons = document.querySelectorAll('.btn-export');
    exportButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            const tableId = this.dataset.table;
            const table = document.getElementById(tableId);
            
            if (table) {
                exportTableToCSV(table, 'export.csv');
            }
        });
    });

    // Prevent default form submission on modal buttons
    const modalButtons = document.querySelectorAll('[data-bs-toggle="modal"]');
    modalButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
        });
    });
    
    // Handle modal form submissions properly
    const modalForms = document.querySelectorAll('.modal form');
    modalForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            // Prevent double submission
            const submitButton = form.querySelector('[type="submit"]');
            if (submitButton) {
                submitButton.disabled = true;
            }
        });
    });

    // Fix for category filter
    const categoryFilter = document.getElementById('categoryFilter');
    if (categoryFilter) {
        categoryFilter.addEventListener('change', function() {
            const selectedCategory = this.value;
            const rows = document.querySelectorAll('tbody tr');
            
            rows.forEach(row => {
                const categoryCell = row.querySelector('td:nth-child(4)');
                if (!categoryCell) return;
                
                const categoryName = categoryCell.textContent.trim();
                if (selectedCategory === '' || categoryName === selectedCategory) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    }

    const togglePasswordBtn = document.getElementById('togglePassword');
        if (togglePasswordBtn) {
            togglePasswordBtn.addEventListener('click', function() {
                const passwordField = document.getElementById('password');
                if (passwordField.type === 'password') {
                    passwordField.type = 'text';
                    this.innerHTML = '<i class="bi bi-eye-slash"></i>';
                } else {
                    passwordField.type = 'password';
                    this.innerHTML = '<i class="bi bi-eye"></i>';
                }
            });
        }
    
    // Fix for breed filter
    const breedFilter = document.getElementById('breedFilter');
    if (breedFilter) {
        breedFilter.addEventListener('change', function() {
            const selectedBreed = this.value;
            const rows = document.querySelectorAll('tbody tr');
            
            rows.forEach(row => {
                const breedCell = row.querySelector('td:nth-child(4)');
                if (!breedCell) return;
                
                const breedName = breedCell.textContent.trim();
                if (selectedBreed === '' || breedName === selectedBreed) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    }
    
    function exportTableToCSV(table, filename) {
        const rows = table.querySelectorAll('tr');
        const csv = [];
        
        for (let i = 0; i < rows.length; i++) {
            const row = [], cols = rows[i].querySelectorAll('td, th');
            
            for (let j = 0; j < cols.length; j++) {
                // Get cell text content, replace commas with semicolons and remove new lines
                let data = cols[j].textContent.replace(/,/g, ';').replace(/\n/g, ' ');
                // Add quotes around the data
                row.push('"' + data + '"');
            }
            
            csv.push(row.join(','));
        }
        
        // Download CSV file
        downloadCSV(csv.join('\n'), filename);
    }
    
    function downloadCSV(csv, filename) {
        const csvFile = new Blob([csv], {type: 'text/csv'});
        const downloadLink = document.createElement('a');
        
        downloadLink.download = filename;
        downloadLink.href = window.URL.createObjectURL(csvFile);
        downloadLink.style.display = 'none';
        document.body.appendChild(downloadLink);
        downloadLink.click();
        document.body.removeChild(downloadLink);
    }
});