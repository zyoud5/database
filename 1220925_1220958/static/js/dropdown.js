document.addEventListener('DOMContentLoaded', function () {
    // Find the dropdown container
    const dropdown = document.querySelector('.sort-dropdown');

    if (dropdown) {
        const button = dropdown.querySelector('.sort-button');
        const menu = dropdown.querySelector('.sort-menu');

        // Toggle the menu when the button is clicked
        button.addEventListener('click', function (event) {
            // Prevent the document click listener from firing immediately
            event.stopPropagation();
            menu.classList.toggle('active');
            button.classList.toggle('active');
        });

        // Close the menu if the user clicks anywhere else on the page
        document.addEventListener('click', function (event) {
            if (!dropdown.contains(event.target)) {
                menu.classList.remove('active');
                button.classList.remove('active');
            }
        });
    }
});
