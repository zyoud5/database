document.addEventListener("DOMContentLoaded", function () {
    const appointmentDateInput = document.getElementById("appointment_date");
    if (appointmentDateInput) {
        appointmentDateInput.addEventListener("change", fetchAvailableTimes);
    }
});

function showBookingForm(serviceId, serviceName, servicePrice) { // serviceImage removed as it's not used
    // These lines try to find elements that don't exist in your HTML
    // and cause the script to fail. They should be removed.
    // document.getElementById("service-price").textContent = "Price: $" + servicePrice;
    // document.getElementById("service-image").src = serviceImage;

    // This is the corrected and simplified function
    document.getElementById("service_id").value = serviceId;
    document.getElementById("service-title").textContent = "Book " + serviceName;
    document.getElementById("booking-section").style.display = "block";

    // Scroll the booking section into view for a better user experience
    document.getElementById("booking-section").scrollIntoView({ behavior: 'smooth' });
}

function fetchAvailableTimes() {
    let serviceId = document.getElementById("service_id").value;
    let date = document.getElementById("appointment_date").value;
    fetch(`/services/available_slots?service_id=${serviceId}&date=${date}`)
        .then(response => response.json())
        .then(times => {
            let timeDropdown = document.getElementById("appointment_time");
            timeDropdown.innerHTML = "";
            if (times.length > 0) {
                times.forEach(time => {
                    let option = document.createElement("option");
                    option.value = time;
                    option.textContent = time;
                    timeDropdown.appendChild(option);
                });
            } else {
                let option = document.createElement("option");
                option.textContent = "No slots available";
                timeDropdown.appendChild(option);
            }
        });
}
