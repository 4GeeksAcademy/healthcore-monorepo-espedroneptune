/**
 * Supplier Directory Frontend Application
 * 
 * This script handles:
 * - Loading suppliers from the API
 * - Filtering by country and category
 * - Creating new suppliers
 * - Updating rates and status
 * - Error handling and user feedback
 * 
 * Key concepts:
 * - Fetch API: Makes HTTP requests to the backend
 * - DOM manipulation: Updates the page dynamically
 * - Event listeners: Responds to user interactions
 * - Error handling: Displays validation errors
 */

// API Base URL (adjust based on your backend location)
const API_BASE_URL = 'http://localhost:8000';

// Application state
const state = {
    suppliers: [],
    filteredSuppliers: [],
    filters: {
        country: '',
        category: ''
    }
};

/**
 * Initialize the application
 */
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    loadSuppliers();
});

/**
 * Set up all event listeners
 */
function setupEventListeners() {
    // Tab switching
    document.querySelectorAll('.tab-button').forEach(button => {
        button.addEventListener('click', (e) => switchTab(e.target.dataset.tab));
    });
    
    // Filters
    document.getElementById('filter-country').addEventListener('change', applyFilters);
    document.getElementById('filter-category').addEventListener('change', applyFilters);
    document.getElementById('clear-filters').addEventListener('click', clearFilters);
    
    // Form submission
    document.getElementById('supplier-form').addEventListener('submit', handleFormSubmit);
}

/**
 * Switch between tabs (Directory vs Register Supplier)
 */
function switchTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Deactivate all buttons
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected tab and activate its button
    document.getElementById(`${tabName}-tab`).classList.add('active');
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
}

/**
 * Load suppliers from API
 */
async function loadSuppliers() {
    try {
        const response = await fetch(`${API_BASE_URL}/suppliers`);
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: Could not load suppliers`);
        }
        
        state.suppliers = await response.json();
        state.filteredSuppliers = [...state.suppliers];
        
        renderSuppliers();
    } catch (error) {
        console.error('Error loading suppliers:', error);
        showError('list-container', `Failed to load suppliers: ${error.message}`);
    }
}

/**
 * Apply filters and update the display
 */
function applyFilters() {
    state.filters.country = document.getElementById('filter-country').value;
    state.filters.category = document.getElementById('filter-category').value;
    
    // Filter suppliers based on selections
    state.filteredSuppliers = state.suppliers.filter(supplier => {
        const countryMatch = !state.filters.country || supplier.country === state.filters.country;
        const categoryMatch = !state.filters.category || supplier.categories.includes(state.filters.category);
        return countryMatch && categoryMatch;
    });
    
    renderSuppliers();
}

/**
 * Clear all filters
 */
function clearFilters() {
    document.getElementById('filter-country').value = '';
    document.getElementById('filter-category').value = '';
    state.filters.country = '';
    state.filters.category = '';
    state.filteredSuppliers = [...state.suppliers];
    renderSuppliers();
}

/**
 * Render suppliers table
 */
function renderSuppliers() {
    const container = document.getElementById('suppliers-container');
    
    if (state.filteredSuppliers.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p>📭 No suppliers found</p>
                <p>Try adjusting your filters or register a new supplier.</p>
            </div>
        `;
        return;
    }
    
    const tableHTML = `
        <table class="supplier-table">
            <thead>
                <tr>
                    <th>Name</th>
                    <th>Country</th>
                    <th>Categories</th>
                    <th>Monthly Rate</th>
                    <th>Status</th>
                    <th>Compliance</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                ${state.filteredSuppliers.map(supplier => renderSupplierRow(supplier)).join('')}
            </tbody>
        </table>
    `;
    
    container.innerHTML = tableHTML;
    
    // Add event listeners to actions
    document.querySelectorAll('.btn-edit-rate').forEach(btn => {
        btn.addEventListener('click', () => editRate(btn.dataset.id));
    });
    
    document.querySelectorAll('.btn-toggle-status').forEach(btn => {
        btn.addEventListener('click', () => toggleStatus(btn.dataset.id, btn.dataset.status));
    });
    
    document.querySelectorAll('.btn-delete').forEach(btn => {
        btn.addEventListener('click', () => deleteSupplier(btn.dataset.id));
    });
}

/**
 * Render a single supplier row
 */
function renderSupplierRow(supplier) {
    const statusClass = supplier.status === 'active' ? 'status-active' : 'status-suspended';
    const statusLabel = supplier.status === 'active' ? '✓ Active' : '⊘ Suspended';
    const complianceLabel = supplier.compliance_agreement || '—';
    const currency = supplier.currency;
    
    // Format categories
    const categoriesHTML = supplier.categories
        .map(cat => `<span class="category-tag">${formatCategory(cat)}</span>`)
        .join('');
    
    // Toggle status button label
    const toggleLabel = supplier.status === 'active' ? 'Suspend' : 'Activate';
    
    return `
        <tr>
            <td class="supplier-name">${escapeHtml(supplier.name)}</td>
            <td>${supplier.country}</td>
            <td><div class="categories-list">${categoriesHTML}</div></td>
            <td class="rate-display">${currency} ${supplier.monthly_rate.toFixed(2)}</td>
            <td><span class="status-badge ${statusClass}">${statusLabel}</span></td>
            <td>${complianceLabel}</td>
            <td>
                <div class="actions">
                    <button class="btn btn-secondary btn-small btn-edit-rate" data-id="${supplier.id}">Edit Rate</button>
                    <button class="btn btn-secondary btn-small btn-toggle-status" data-id="${supplier.id}" data-status="${supplier.status}">${toggleLabel}</button>
                    <button class="btn btn-danger btn-small btn-delete" data-id="${supplier.id}">Delete</button>
                </div>
            </td>
        </tr>
    `;
}

/**
 * Format category name for display
 */
function formatCategory(category) {
    const labels = {
        'medical_supplies': 'Medical Supplies',
        'laboratory_services': 'Lab Services',
        'pharmaceutical': 'Pharma',
        'clinical_software': 'Clinical SW',
        'it_infrastructure': 'IT',
        'hr_and_payroll_software': 'HR/Payroll',
        'cleaning_and_facilities': 'Facilities',
        'patient_communication': 'Patient Comms',
        'billing_and_coding_software': 'Billing',
        'training_platforms': 'Training'
    };
    return labels[category] || category;
}

/**
 * Edit supplier rate
 */
async function editRate(supplierId) {
    const supplier = state.suppliers.find(s => s.id === parseInt(supplierId));
    if (!supplier) return;
    
    const newRate = prompt(
        `Update monthly rate for "${supplier.name}":\n(Current: ${supplier.currency} ${supplier.monthly_rate.toFixed(2)})`,
        supplier.monthly_rate.toString()
    );
    
    if (newRate === null) return; // User cancelled
    
    const rateValue = parseFloat(newRate);
    if (isNaN(rateValue) || rateValue <= 0) {
        alert('Please enter a valid positive number');
        return;
    }
    
    try {
        const response = await fetch(
            `${API_BASE_URL}/suppliers/${supplierId}/rate`,
            {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ monthly_rate: rateValue })
            }
        );
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail?.message || `HTTP ${response.status}`);
        }
        
        // Update local state
        const updated = await response.json();
        const idx = state.suppliers.findIndex(s => s.id === updated.id);
        if (idx !== -1) {
            state.suppliers[idx] = updated;
            applyFilters(); // Re-render with filters
        }
        
        alert(`✓ Rate updated to ${supplier.currency} ${rateValue.toFixed(2)}`);
    } catch (error) {
        console.error('Error updating rate:', error);
        alert(`Error updating rate: ${error.message}`);
    }
}

/**
 * Toggle supplier status (active <-> suspended)
 */
async function toggleStatus(supplierId, currentStatus) {
    const newStatus = currentStatus === 'active' ? 'suspended' : 'active';
    const supplier = state.suppliers.find(s => s.id === parseInt(supplierId));
    
    if (!confirm(`${newStatus === 'suspended' ? 'Suspend' : 'Activate'} "${supplier.name}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(
            `${API_BASE_URL}/suppliers/${supplierId}/status`,
            {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ status: newStatus })
            }
        );
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail?.message || `HTTP ${response.status}`);
        }
        
        // Update local state
        const updated = await response.json();
        const idx = state.suppliers.findIndex(s => s.id === updated.id);
        if (idx !== -1) {
            state.suppliers[idx] = updated;
            applyFilters(); // Re-render
        }
        
        alert(`✓ Supplier ${newStatus === 'active' ? 'activated' : 'suspended'}`);
    } catch (error) {
        console.error('Error toggling status:', error);
        alert(`Error updating status: ${error.message}`);
    }
}

/**
 * Delete a supplier
 */
async function deleteSupplier(supplierId) {
    const supplier = state.suppliers.find(s => s.id === parseInt(supplierId));
    
    if (!confirm(`Delete "${supplier.name}"? This cannot be undone.`)) {
        return;
    }
    
    try {
        const response = await fetch(
            `${API_BASE_URL}/suppliers/${supplierId}`,
            { method: 'DELETE' }
        );
        
        if (!response.ok && response.status !== 204) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        // Update local state
        state.suppliers = state.suppliers.filter(s => s.id !== parseInt(supplierId));
        applyFilters(); // Re-render
        
        alert('✓ Supplier deleted');
    } catch (error) {
        console.error('Error deleting supplier:', error);
        alert(`Error deleting supplier: ${error.message}`);
    }
}

/**
 * Handle form submission (create new supplier)
 */
async function handleFormSubmit(e) {
    e.preventDefault();
    
    const messageEl = document.getElementById('form-message');
    messageEl.textContent = '';
    messageEl.classList.remove('show', 'message-success', 'message-error');
    
    // Gather form data
    const formData = new FormData(e.target);
    
    // Get selected categories
    const categories = Array.from(formData.getAll('categories')).filter(c => c);
    if (categories.length === 0) {
        showFormError(messageEl, ['Please select at least one service category']);
        return;
    }
    
    // Determine currency based on country
    const country = formData.get('country');
    const currency = country === 'USA' ? 'USD' : 'GBP';
    
    // Prepare supplier data
    const supplierData = {
        name: formData.get('name'),
        country: country,
        categories: categories,
        monthly_rate: parseFloat(formData.get('monthly_rate')),
        currency: currency,
        status: 'active',
        compliance_agreement: formData.get('compliance_agreement') || null,
        contract_renewal_date: formData.get('contract_renewal_date') || null,
        contact_email: formData.get('contact_email') || null,
        notes: formData.get('notes') || null
    };
    
    try {
        const response = await fetch(`${API_BASE_URL}/suppliers`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(supplierData)
        });
        
        if (!response.ok) {
            const error = await response.json();
            const errors = extractErrors(error);
            throw new Error(errors.join(', '));
        }
        
        const newSupplier = await response.json();
        
        // Update local state
        state.suppliers.push(newSupplier);
        applyFilters();
        
        // Show success message
        showFormSuccess(messageEl, `✓ Supplier "${newSupplier.name}" registered successfully`);
        
        // Reset form
        e.target.reset();
        
        // Switch to Directory tab
        setTimeout(() => switchTab('list'), 2000);
    } catch (error) {
        console.error('Error creating supplier:', error);
        showFormError(messageEl, [error.message || 'An error occurred while registering the supplier']);
    }
}

/**
 * Extract validation errors from API response
 */
function extractErrors(errorData) {
    const errors = [];
    
    if (Array.isArray(errorData.detail)) {
        errorData.detail.forEach(err => {
            const field = err.loc?.[1] || 'unknown';
            const msg = err.msg || 'Invalid value';
            errors.push(`${field}: ${msg}`);
        });
    } else if (errorData.detail) {
        errors.push(errorData.detail);
    } else {
        errors.push('Unknown error');
    }
    
    return errors;
}

/**
 * Show form success message
 */
function showFormSuccess(messageEl, message) {
    messageEl.classList.add('show', 'message-success');
    messageEl.textContent = message;
}

/**
 * Show form error message
 */
function showFormError(messageEl, errors) {
    messageEl.classList.add('show', 'message-error');
    
    if (Array.isArray(errors)) {
        messageEl.innerHTML = `
            <strong>❌ Validation Error</strong>
            <ul class="error-list">
                ${errors.map(e => `<li>${escapeHtml(e)}</li>`).join('')}
            </ul>
        `;
    } else {
        messageEl.textContent = `❌ Error: ${errors}`;
    }
}

/**
 * Show error in container
 */
function showError(containerId, message) {
    const container = document.getElementById(containerId);
    if (container) {
        container.innerHTML = `
            <div class="message message-error show">
                <strong>❌ Error</strong>
                <p>${escapeHtml(message)}</p>
            </div>
        `;
    }
}

/**
 * Escape HTML special characters
 */
function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}
