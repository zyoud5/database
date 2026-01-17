// This script handles the dynamic display of form fields based on the selected role.

document.addEventListener('DOMContentLoaded', function () {
    // Get the container for role radio buttons
    const roleSelectionContainer = document.getElementById('roleSelectionContainer');
    // Get all the divs that contain role-specific fields
    const allRoleFields = document.querySelectorAll('.role-fields');

    // Get the individual field containers
    const customerFields = document.getElementById('customer-fields');
    const managerFields = document.getElementById('manager-fields');
    const vetFields = document.getElementById('vet-fields');

    // Function to hide all role-specific field sections
    function hideAllRoleFields() {
        allRoleFields.forEach(fieldSection => {
            fieldSection.style.display = 'none';
            // Disable all inputs within the hidden section
            fieldSection.querySelectorAll('input').forEach(input => {
                input.required = false;
            });
        });
    }

    // Function to show fields for a specific role
    function showFieldsForRole(role) {
        // First, hide everything to ensure a clean slate
        hideAllRoleFields();

        let fieldsToShow = null;
        if (role === 'customer') {
            fieldsToShow = customerFields;
        } else if (role === 'manager') {
            fieldsToShow = managerFields;
        } else if (role === 'vet') {
            fieldsToShow = vetFields;
        }
        
        // If a matching field set is found, display it and make its inputs required
        if (fieldsToShow) {
            fieldsToShow.style.display = 'block';
            // Set required attribute for the visible fields for form validation
            // Example: Make first and last name required for all roles
            fieldsToShow.querySelectorAll('.required-field').forEach(input => {
                input.required = true;
            });
        }
    }

    // Add an event listener to the role selection container
    roleSelectionContainer.addEventListener('change', function (event) {
        // Check if the changed element is a radio button
        if (event.target.name === 'role') {
            const selectedRole = event.target.value;
            showFieldsForRole(selectedRole);
        }
    });

    // Initial setup on page load: check if a role is already selected (e.g., due to form error reload)
    const initiallySelectedRole = document.querySelector('input[name="role"]:checked');
    if (initiallySelectedRole) {
        showFieldsForRole(initiallySelectedRole.value);
    } else {
        // If no role is selected initially, hide all fields
        hideAllRoleFields();
    }
});
