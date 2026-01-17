document.addEventListener('DOMContentLoaded', function () {
    const filterButton = document.getElementById('filterButton');
    const filterDropdown = document.getElementById('filterDropdown');
    const filterForm = document.getElementById('filterForm');

    if (!filterButton || !filterDropdown) {
        return; // Exit if essential elements are not found
    }

    // --- Toggle Dropdown Visibility ---
    filterButton.addEventListener('click', function (event) {
        event.stopPropagation(); // Prevent click from closing the dropdown immediately
        const isShown = filterDropdown.classList.toggle('show');
        filterButton.classList.toggle('active', isShown);
    });

    // --- Close Dropdown when clicking outside ---
    document.addEventListener('click', function (event) {
        if (!filterDropdown.contains(event.target) && !filterButton.contains(event.target)) {
            filterDropdown.classList.remove('show');
            filterButton.classList.remove('active');
        }
    });
    
    // Prevent dropdown from closing when clicking inside it
    filterDropdown.addEventListener('click', function(event) {
        event.stopPropagation();
    });

    // --- Reset Form Button ---
    const resetButton = filterDropdown.querySelector('button[type="reset"]');
    if (resetButton) {
        resetButton.addEventListener('click', function() {
            // Manually clear all form inputs
            filterForm.reset();
            
            // Uncheck all checkboxes
            const checkboxes = filterForm.querySelectorAll('input[type="checkbox"]');
            checkboxes.forEach(cb => cb.checked = false);
            
            // Uncheck all radio buttons in the gender toggle
            const radios = filterForm.querySelectorAll('input[type="radio"]');
            radios.forEach(rb => rb.checked = false);

            // After resetting, submit the form to show all results
            filterForm.submit();
        });
    }
});
