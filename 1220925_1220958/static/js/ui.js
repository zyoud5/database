// UI Effects and Animations
// Particle Effects System
class ParticleSystem {
    constructor() {
        this.particles = [];
        this.colors = ['#4ecdc4', '#ff6b6b', '#45b7d1', '#96ceb4', '#ffeaa7'];
        this.canvas = null;
        this.ctx = null;
        this.animationId = null;
    }

    init(canvasId) {
        this.canvas = document.getElementById(canvasId);
        if (!this.canvas) {
            this.canvas = document.createElement('canvas');
            this.canvas.id = canvasId;
            document.body.appendChild(this.canvas);
        }
        this.ctx = this.canvas.getContext('2d');
        this.resize();
        window.addEventListener('resize', () => this.resize());
    }

    resize() {
        this.canvas.width = window.innerWidth;
        this.canvas.height = window.innerHeight;
    }

    createParticle(x, y, options = {}) {
        const particle = {
            x: x || Math.random() * this.canvas.width,
            y: y || Math.random() * this.canvas.height,
            vx: (Math.random() - 0.5) * (options.speed || 2),
            vy: (Math.random() - 0.5) * (options.speed || 2),
            size: Math.random() * (options.maxSize || 5) + 1,
            color: options.color || this.colors[Math.floor(Math.random() * this.colors.length)],
            alpha: options.alpha || 1,
            decay: options.decay || 0.02,
            life: options.life || 1
        };
        this.particles.push(particle);
    }

    update() {
        for (let i = this.particles.length - 1; i >= 0; i--) {
            const p = this.particles[i];
            p.x += p.vx;
            p.y += p.vy;
            p.life -= p.decay;
            p.alpha = p.life;

            if (p.life <= 0 || p.x < 0 || p.x > this.canvas.width || p.y < 0 || p.y > this.canvas.height) {
                this.particles.splice(i, 1);
            }
        }
    }

    render() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.particles.forEach(p => {
            this.ctx.save();
            this.ctx.globalAlpha = p.alpha;
            this.ctx.fillStyle = p.color;
            this.ctx.beginPath();
            this.ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
            this.ctx.fill();
            this.ctx.restore();
        });
    }

    animate() {
        this.update();
        this.render();
        this.animationId = requestAnimationFrame(() => this.animate());
    }

    start() {
        if (!this.animationId) {
            this.animate();
        }
    }

    stop() {
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
            this.animationId = null;
        }
    }

    burst(x, y, count = 20) {
        for (let i = 0; i < count; i++) {
            this.createParticle(x, y, {
                speed: Math.random() * 6 + 2,
                maxSize: 8,
                decay: 0.05
            });
        }
    }
}

// Smooth Animations Utility
class SmoothAnimations {
    static easeInOut(t) {
        return t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t;
    }

    static easeOut(t) {
        return 1 - Math.pow(1 - t, 3);
    }

    static easeIn(t) {
        return t * t * t;
    }

    static animate(element, properties, duration = 300, easing = this.easeOut) {
        const startTime = performance.now();
        const startValues = {};
        
        // Get initial values
        Object.keys(properties).forEach(prop => {
            const computedStyle = window.getComputedStyle(element);
            startValues[prop] = parseFloat(computedStyle[prop]) || 0;
        });

        const animate = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const easedProgress = easing(progress);

            Object.keys(properties).forEach(prop => {
                const start = startValues[prop];
                const end = properties[prop];
                const current = start + (end - start) * easedProgress;
                
                if (prop === 'opacity') {
                    element.style[prop] = current;
                } else {
                    element.style[prop] = current + 'px';
                }
            });

            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };

        requestAnimationFrame(animate);
    }

    static fadeIn(element, duration = 300) {
        element.style.opacity = '0';
        element.style.display = 'block';
        this.animate(element, { opacity: 1 }, duration);
    }

    static fadeOut(element, duration = 300) {
        this.animate(element, { opacity: 0 }, duration);
        setTimeout(() => {
            element.style.display = 'none';
        }, duration);
    }

    static slideIn(element, direction = 'left', duration = 300) {
        const transforms = {
            left: 'translateX(-100%)',
            right: 'translateX(100%)',
            up: 'translateY(-100%)',
            down: 'translateY(100%)'
        };
        
        element.style.transform = transforms[direction];
        element.style.display = 'block';
        
        setTimeout(() => {
            element.style.transition = `transform ${duration}ms ease-out`;
            element.style.transform = 'translate(0, 0)';
        }, 10);
    }
}

// Interactive Hover Effects
class HoverEffects {
    static addRipple(element) {
        element.addEventListener('click', function(e) {
            const ripple = document.createElement('span');
            const rect = this.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;
            
            ripple.style.cssText = `
                position: absolute;
                border-radius: 50%;
                background: rgba(255, 255, 255, 0.6);
                transform: scale(0);
                animation: ripple 0.6s linear;
                width: ${size}px;
                height: ${size}px;
                left: ${x}px;
                top: ${y}px;
                pointer-events: none;
            `;
            
            this.appendChild(ripple);
            
            setTimeout(() => {
                ripple.remove();
            }, 600);
        });
        
        // Add required CSS if not exists
        if (!document.getElementById('ripple-styles')) {
            const style = document.createElement('style');
            style.id = 'ripple-styles';
            style.textContent = `
                @keyframes ripple {
                    to {
                        transform: scale(4);
                        opacity: 0;
                    }
                }
            `;
            document.head.appendChild(style);
        }
    }

    static addFloat(element, intensity = 10) {
        let isFloating = false;
        
        element.addEventListener('mouseenter', () => {
            if (!isFloating) {
                isFloating = true;
                element.style.transition = 'transform 0.3s ease';
                element.style.transform = `translateY(-${intensity}px)`;
            }
        });
        
        element.addEventListener('mouseleave', () => {
            isFloating = false;
            element.style.transform = 'translateY(0)';
        });
    }

    static addTilt(element, maxTilt = 15) {
        element.addEventListener('mousemove', (e) => {
            const rect = element.getBoundingClientRect();
            const centerX = rect.left + rect.width / 2;
            const centerY = rect.top + rect.height / 2;
            
            const deltaX = (e.clientX - centerX) / (rect.width / 2);
            const deltaY = (e.clientY - centerY) / (rect.height / 2);
            
            const tiltX = deltaY * maxTilt;
            const tiltY = -deltaX * maxTilt;
            
            element.style.transform = `perspective(1000px) rotateX(${tiltX}deg) rotateY(${tiltY}deg)`;
        });
        
        element.addEventListener('mouseleave', () => {
            element.style.transform = 'perspective(1000px) rotateX(0deg) rotateY(0deg)';
        });
    }
}

// Loading Animations
class LoadingAnimations {
    static createSpinner(container, size = 40, color = '#4ecdc4') {
        const spinner = document.createElement('div');
        spinner.className = 'ui-spinner';
        spinner.style.cssText = `
            width: ${size}px;
            height: ${size}px;
            border: 3px solid rgba(0,0,0,0.1);
            border-top: 3px solid ${color};
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 20px auto;
        `;
        
        container.appendChild(spinner);
        
        // Add spinner animation if not exists
        if (!document.getElementById('spinner-styles')) {
            const style = document.createElement('style');
            style.id = 'spinner-styles';
            style.textContent = `
                @keyframes spin {
                    0% { transform: rotate(0deg); }
                    100% { transform: rotate(360deg); }
                }
            `;
            document.head.appendChild(style);
        }
        
        return spinner;
    }

    static createPulse(container, color = '#4ecdc4') {
        const pulse = document.createElement('div');
        pulse.className = 'ui-pulse';
        pulse.style.cssText = `
            width: 20px;
            height: 20px;
            background: ${color};
            border-radius: 50%;
            animation: pulse 1.5s ease-in-out infinite;
            margin: 20px auto;
        `;
        
        container.appendChild(pulse);
        
        // Add pulse animation if not exists
        if (!document.getElementById('pulse-styles')) {
            const style = document.createElement('style');
            style.id = 'pulse-styles';
            style.textContent = `
                @keyframes pulse {
                    0% {
                        transform: scale(0);
                        opacity: 1;
                    }
                    100% {
                        transform: scale(1);
                        opacity: 0;
                    }
                }
            `;
            document.head.appendChild(style);
        }
        
        return pulse;
    }

    static createDots(container, color = '#4ecdc4') {
        const dotsContainer = document.createElement('div');
        dotsContainer.style.cssText = `
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 5px;
            margin: 20px auto;
        `;
        
        for (let i = 0; i < 3; i++) {
            const dot = document.createElement('div');
            dot.style.cssText = `
                width: 8px;
                height: 8px;
                background: ${color};
                border-radius: 50%;
                animation: dots 1.4s ease-in-out infinite both;
                animation-delay: ${i * 0.16}s;
            `;
            dotsContainer.appendChild(dot);
        }
        
        container.appendChild(dotsContainer);
        
        // Add dots animation if not exists
        if (!document.getElementById('dots-styles')) {
            const style = document.createElement('style');
            style.id = 'dots-styles';
            style.textContent = `
                @keyframes dots {
                    0%, 80%, 100% {
                        transform: scale(0);
                    }
                    40% {
                        transform: scale(1);
                    }
                }
            `;
            document.head.appendChild(style);
        }
        
        return dotsContainer;
    }
}

// Scroll Animations
class ScrollAnimations {
    constructor() {
        this.observers = new Map();
        this.init();
    }

    init() {
        // Add base styles for scroll animations
        if (!document.getElementById('scroll-animation-styles')) {
            const style = document.createElement('style');
            style.id = 'scroll-animation-styles';
            style.textContent = `
                .scroll-fade-in {
                    opacity: 0;
                    transform: translateY(30px);
                    transition: opacity 0.6s ease, transform 0.6s ease;
                }
                .scroll-fade-in.visible {
                    opacity: 1;
                    transform: translateY(0);
                }
                .scroll-slide-left {
                    opacity: 0;
                    transform: translateX(-50px);
                    transition: opacity 0.6s ease, transform 0.6s ease;
                }
                .scroll-slide-left.visible {
                    opacity: 1;
                    transform: translateX(0);
                }
                .scroll-slide-right {
                    opacity: 0;
                    transform: translateX(50px);
                    transition: opacity 0.6s ease, transform 0.6s ease;
                }
                .scroll-slide-right.visible {
                    opacity: 1;
                    transform: translateX(0);
                }
            `;
            document.head.appendChild(style);
        }
    }

    observe(elements, options = {}) {
        const defaultOptions = {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        };
        
        const observerOptions = { ...defaultOptions, ...options };
        
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                }
            });
        }, observerOptions);
        
        elements.forEach(el => observer.observe(el));
        this.observers.set(elements, observer);
    }

    fadeInOnScroll(selector) {
        const elements = document.querySelectorAll(selector);
        elements.forEach(el => el.classList.add('scroll-fade-in'));
        this.observe(elements);
    }

    slideLeftOnScroll(selector) {
        const elements = document.querySelectorAll(selector);
        elements.forEach(el => el.classList.add('scroll-slide-left'));
        this.observe(elements);
    }

    slideRightOnScroll(selector) {
        const elements = document.querySelectorAll(selector);
        elements.forEach(el => el.classList.add('scroll-slide-right'));
        this.observe(elements);
    }
}

// Export classes for use
window.ParticleSystem = ParticleSystem;
window.SmoothAnimations = SmoothAnimations;
window.HoverEffects = HoverEffects;
window.LoadingAnimations = LoadingAnimations;
window.ScrollAnimations = ScrollAnimations;

// Usage Examples:
/*
// Particle System
const particles = new ParticleSystem();
particles.init('particle-canvas');
particles.start();
document.addEventListener('click', (e) => {
    particles.burst(e.clientX, e.clientY);
});

// Smooth Animations
const element = document.querySelector('.my-element');
SmoothAnimations.fadeIn(element);
SmoothAnimations.animate(element, { width: 200, height: 100 }, 500);

// Hover Effects
HoverEffects.addRipple(document.querySelector('.button'));
HoverEffects.addFloat(document.querySelector('.card'));
HoverEffects.addTilt(document.querySelector('.image'));

// Loading Animations
LoadingAnimations.createSpinner(document.querySelector('.loading'));
LoadingAnimations.createDots(document.querySelector('.loading'));

// Scroll Animations
const scrollAnim = new ScrollAnimations();
scrollAnim.fadeInOnScroll('.fade-element');
scrollAnim.slideLeftOnScroll('.slide-left');
*/