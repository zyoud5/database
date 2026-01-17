// Main JavaScript file for core functionality

// DOM Elements
const elements = {
    loading: document.getElementById('loading'),
    header: document.querySelector('.header'),
    cartBtn: document.getElementById('cartBtn'),
    cartCount: document.getElementById('cartCount'),
    loginBtn: document.getElementById('loginBtn')
};

// Application State
const appState = {
    cartItems: 3,
    isLoading: true
};

// Loading Screen Handler
function handleLoading() {
    window.addEventListener('load', function() {
        setTimeout(() => {
            if (elements.loading) {
                elements.loading.style.opacity = '0';
                setTimeout(() => {
                    elements.loading.style.display = 'none';
                    appState.isLoading = false;
                }, 500);
            }
        }, 1000);
    });
}

// Header Scroll Effect
function handleHeaderScroll() {
    let ticking = false;
    
    function updateHeader() {
        if (elements.header) {
            if (window.scrollY > 100) {
                elements.header.style.background = 'rgba(255, 255, 255, 0.98)';
                elements.header.style.boxShadow = '0 8px 32px rgba(0, 0, 0, 0.15)';
            } else {
                elements.header.style.background = 'rgba(255, 255, 255, 0.95)';
                elements.header.style.boxShadow = '0 8px 32px rgba(0, 0, 0, 0.1)';
            }
        }
        ticking = false;
    }

    window.addEventListener('scroll', function() {
        if (!ticking) {
            requestAnimationFrame(updateHeader);
            ticking = true;
        }
    });
}

// Cart Functionality
function initCartFunctionality() {
    if (elements.cartBtn && elements.cartCount) {
        elements.cartBtn.addEventListener('click', function(e) {
            e.preventDefault();
            
            // Animate cart button
            this.style.transform = 'scale(0.95)';
            setTimeout(() => {
                this.style.transform = 'scale(1)';
            }, 150);

            // Update cart count
            appState.cartItems++;
            elements.cartCount.textContent = appState.cartItems;
            
            // Add bounce animation to cart count
            elements.cartCount.style.animation = 'none';
            setTimeout(() => {
                elements.cartCount.style.animation = 'pulse 2s infinite';
            }, 10);

            // Show notification
            showNotification('Item added to cart!', 'success');
        });
    }
}

// Login Button Functionality
function initLoginFunctionality() {
    if (elements.loginBtn) {
        elements.loginBtn.addEventListener('click', function(e) {
            // Only prevent default if it's not a proper link
            if (this.getAttribute('href') === '#') {
                e.preventDefault();
                showNotification('Login feature coming soon!', 'info');
            }
        });
    }
}

// Notification System
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    
    // Add slide-in animation
    notification.style.animation = 'slideInRight 0.3s ease-out';
    
    document.body.appendChild(notification);

    // Add required CSS for animation if not exists
    if (!document.querySelector('#notification-styles')) {
        const style = document.createElement('style');
        style.id = 'notification-styles';
        style.textContent = `
            @keyframes slideInRight {
                from {
                    opacity: 0;
                    transform: translateX(100px);
                }
                to {
                    opacity: 1;
                    transform: translateX(0);
                }
            }
        `;
        document.head.appendChild(style);
    }

    // Auto remove after 3 seconds
    setTimeout(() => {
        removeNotification(notification);
    }, 3000);

    // Remove on click
    notification.addEventListener('click', () => {
        removeNotification(notification);
    });
}

function removeNotification(notification) {
    notification.style.animation = 'slideInRight 0.3s ease-out reverse';
    setTimeout(() => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    }, 300);
}

// Enhanced Navigation Links
function initNavigationLinks() {
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', function(e) {
            // Add click animation
            this.style.transform = 'scale(0.95)';
            setTimeout(() => {
                this.style.transform = 'scale(1)';
            }, 100);

            // Handle smooth scrolling for internal links
            const href = this.getAttribute('href');
            if (href && href.startsWith('#') && href !== '#') {
                e.preventDefault();
                const targetId = href.substring(1);
                const target = document.getElementById(targetId);
                if (target) {
                    window.scrollTo({
                        top: target.offsetTop - 80, // Adjust for fixed header
                        behavior: 'smooth'
                    });
                }
            }
        });
    });
}

// Hero Buttons Functionality
function initHeroButtons() {
    document.querySelectorAll('.btn-hero').forEach(btn => {
        btn.addEventListener('click', function(e) {
            // Add click animation
            this.style.transform = 'translateY(-3px) scale(0.95)';
            setTimeout(() => {
                this.style.transform = 'translateY(-3px) scale(1)';
            }, 100);

            // Show notification for demo purposes if href is #
            if (this.getAttribute('href') === '#') {
                e.preventDefault();
                const action = this.textContent.trim();
                showNotification(`${action} feature coming soon!`, 'info');
            }
        });
    });
}

// Feature Cards Enhancement
function initFeatureCards() {
    document.querySelectorAll('.feature-card').forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-10px) scale(1.02)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });
}

// Keyboard Event Handlers
function initKeyboardHandlers() {
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            // Remove all notifications
            document.querySelectorAll('.notification').forEach(notification => {
                removeNotification(notification);
            });
        }
    });
}

// Form Enhancement
function initFormEnhancements() {
    // Add focus effects to form inputs
    document.querySelectorAll('input, select, textarea').forEach(input => {
        input.addEventListener('focus', function() {
            this.style.transform = 'translateY(-2px)';
        });
        
        input.addEventListener('blur', function() {
            this.style.transform = 'translateY(0)';
        });
    });
}

// Utility Functions
const utils = {
    debounce: function(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },
    
    throttle: function(func, limit) {
        let inThrottle;
        return function() {
            const args = arguments;
            const context = this;
            if (!inThrottle) {
                func.apply(context, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }
};

// Initialize all functionality
function init() {
    handleLoading();
    handleHeaderScroll();
    initCartFunctionality();
    initLoginFunctionality();
    initNavigationLinks();
    initHeroButtons();
    initFeatureCards();
    initKeyboardHandlers();
    initFormEnhancements();
    
    console.log('PawPerfect initialized successfully!');
}

// Start the application
document.addEventListener('DOMContentLoaded', init);

// Export for use in other files if needed
window.PawPerfect = {
    showNotification,
    utils,
    appState
};