// Form validation
document.addEventListener('DOMContentLoaded', function() {
    // Add fade-in animation to cards
    const cards = document.querySelectorAll('.card');
    cards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.1}s`;
        card.classList.add('fade-in');
    });

    // Form validation for login/register (skip booking form — has its own logic)
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        if (form.id === 'bookingForm') {
            return;
        }
        form.addEventListener('submit', function(e) {
            const inputs = form.querySelectorAll('input[required]');
            let isValid = true;

            inputs.forEach(input => {
                if (!input.value.trim()) {
                    input.classList.add('is-invalid');
                    isValid = false;
                } else {
                    input.classList.remove('is-invalid');
                }
            });

            if (!isValid) {
                e.preventDefault();
                alert('Please fill in all required fields.');
            }
        });
    });

    // Date validation for booking
    const checkInInput = document.querySelector('input[name="check_in"]');
    const checkOutInput = document.querySelector('input[name="check_out"]');

    if (checkInInput && checkOutInput) {
        const minCheckIn = checkInInput.getAttribute('min');
        const advanceMsg = 'Bookings must be made at least 2 days before the check-in date.';

        checkInInput.addEventListener('change', function() {
            checkOutInput.min = this.value;
            if (minCheckIn && this.value && this.value < minCheckIn) {
                alert(advanceMsg);
                this.value = minCheckIn || '';
            }
        });

        checkOutInput.addEventListener('change', function() {
            if (this.value < checkInInput.value) {
                alert('Check-out date must be after check-in date.');
                this.value = '';
            }
        });

        const bookingForm = document.getElementById('bookingForm');
        if (bookingForm && minCheckIn) {
            bookingForm.addEventListener('submit', function(e) {
                if (checkInInput.value && checkInInput.value < minCheckIn) {
                    e.preventDefault();
                    alert(advanceMsg);
                }
            });
        }
    }

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    });

    // Smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const href = this.getAttribute('href');
            if (href === '#') return;
            
            e.preventDefault();
            const target = document.querySelector(href);
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth'
                });
            }
        });
    });

    // Add loading spinner to forms on submit (skip booking form — handled inline)
    forms.forEach(form => {
        if (form.id === 'bookingForm') {
            return;
        }
        form.addEventListener('submit', function() {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status"></span> Processing...';
                submitBtn.disabled = true;
            }
        });
    });
});

// Utility functions
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.querySelector('.container').prepend(alertDiv);
}