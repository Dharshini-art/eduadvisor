/**
 * Global Theme Manager for EduAdvisor
 * This script ensures consistent theming across all pages
 */

class GlobalThemeManager {
    constructor() {
        this.currentTheme = localStorage.getItem('theme') || 'light';
        this.themeToggle = null;
        this.init();
    }

    init() {
        this.applyTheme(this.currentTheme);
        this.setupThemeToggle();
        this.setupThemeSync();
        this.setupPageSpecificTheming();
    }

    applyTheme(theme) {
        const body = document.body;
        const html = document.documentElement;
        
        // Remove existing theme classes
        body.classList.remove('light', 'dark');
        html.classList.remove('light', 'dark');
        
        // Apply new theme
        body.classList.add(theme);
        html.classList.add(theme);
        
        // Update CSS custom properties
        this.updateCSSVariables(theme);
        
        // Update theme icon
        this.updateThemeIcon(theme);
        
        // Store theme preference
        localStorage.setItem('theme', theme);
        this.currentTheme = theme;
        
        // Notify other components
        this.notifyThemeChange(theme);
        
        // Apply page-specific theming
        this.applyPageSpecificTheme(theme);
    }

    updateCSSVariables(theme) {
        const root = document.documentElement;
        
        if (theme === 'dark') {
            root.style.setProperty('--bg-primary', 'linear-gradient(135deg, #1a202c 0%, #2d3748 100%)');
            root.style.setProperty('--bg-secondary', 'rgba(26, 32, 44, 0.95)');
            root.style.setProperty('--text-primary', '#f7fafc');
            root.style.setProperty('--text-secondary', '#e2e8f0');
            root.style.setProperty('--sidebar-bg', 'linear-gradient(180deg, #1a202c 0%, #2d3748 100%)');
            root.style.setProperty('--sidebar-text', '#f7fafc');
            root.style.setProperty('--card-bg', '#2d3748');
            root.style.setProperty('--card-shadow', '0 4px 6px -1px rgba(0, 0, 0, 0.3)');
            root.style.setProperty('--border-color', '#4a5568');
            root.style.setProperty('--hover-bg', '#4a5568');
        } else {
            root.style.setProperty('--bg-primary', 'linear-gradient(135deg, #ff6b35 0%, #f7931e 100%)');
            root.style.setProperty('--bg-secondary', 'rgba(255, 255, 255, 0.95)');
            root.style.setProperty('--text-primary', '#1a202c');
            root.style.setProperty('--text-secondary', '#4a5568');
            root.style.setProperty('--sidebar-bg', 'linear-gradient(180deg, #2c3e50 0%, #34495e 100%)');
            root.style.setProperty('--sidebar-text', '#ecf0f1');
            root.style.setProperty('--card-bg', '#ffffff');
            root.style.setProperty('--card-shadow', '0 4px 6px -1px rgba(0, 0, 0, 0.1)');
            root.style.setProperty('--border-color', '#e2e8f0');
            root.style.setProperty('--hover-bg', '#f7fafc');
        }
    }

    updateThemeIcon(theme) {
        // Update theme toggle in sidebar
        const sidebarToggle = document.getElementById('themeToggle');
        if (sidebarToggle) {
            const icon = sidebarToggle.querySelector('i');
            if (icon) {
                if (theme === 'dark') {
                    icon.className = 'fas fa-moon text-sm';
                } else {
                    icon.className = 'fas fa-sun text-sm';
                }
            }
        }

        // Update any other theme toggles on the page
        const allThemeToggles = document.querySelectorAll('[data-theme-toggle]');
        allThemeToggles.forEach(toggle => {
            const icon = toggle.querySelector('i');
            if (icon) {
                if (theme === 'dark') {
                    icon.className = 'fas fa-moon';
                } else {
                    icon.className = 'fas fa-sun';
                }
            }
        });
    }

    setupThemeToggle() {
        // Setup sidebar theme toggle
        const sidebarToggle = document.getElementById('themeToggle');
        if (sidebarToggle) {
            sidebarToggle.addEventListener('click', () => {
                this.toggleTheme();
            });
        }

        // Setup any other theme toggles on the page
        const allThemeToggles = document.querySelectorAll('[data-theme-toggle]');
        allThemeToggles.forEach(toggle => {
            toggle.addEventListener('click', () => {
                this.toggleTheme();
            });
        });
    }

    setupThemeSync() {
        // Listen for theme changes from other tabs/windows
        window.addEventListener('storage', (e) => {
            if (e.key === 'theme' && e.newValue !== this.currentTheme) {
                this.applyTheme(e.newValue);
            }
        });

        // Listen for theme changes from other components
        window.addEventListener('themeChanged', (e) => {
            if (e.detail.theme !== this.currentTheme) {
                this.applyTheme(e.detail.theme);
            }
        });
    }

    setupPageSpecificTheming() {
        // Apply page-specific theming based on current page
        const currentPath = window.location.pathname;
        
        // Add page-specific theme classes
        document.body.setAttribute('data-page', currentPath.replace('/', '') || 'dashboard');
        
        // Apply specific theming for different pages
        this.applyPageSpecificTheme(this.currentTheme);
    }

    applyPageSpecificTheme(theme) {
        const page = document.body.getAttribute('data-page');
        
        // Dashboard specific theming
        if (page === 'dashboard') {
            this.themeDashboard(theme);
        }
        
        // Academic Profile specific theming
        if (page === 'academic_profile') {
            this.themeAcademicProfile(theme);
        }
        
        // Career Exploration specific theming
        if (page === 'career_exploration') {
            this.themeCareerExploration(theme);
        }
        
        // Skill Assessment specific theming
        if (page === 'skill_assessment') {
            this.themeSkillAssessment(theme);
        }
        
        // Progress Tracking specific theming
        if (page === 'progress_tracking') {
            this.themeProgressTracking(theme);
        }
        
        // Exams specific theming
        if (page === 'exams') {
            this.themeExams(theme);
        }
        
        // Feedback specific theming
        if (page === 'feedback') {
            this.themeFeedback(theme);
        }
    }

    themeDashboard(theme) {
        // Dashboard specific theme adjustments
        const cards = document.querySelectorAll('.card, .upload-card');
        cards.forEach(card => {
            if (theme === 'dark') {
                card.style.backgroundColor = 'var(--card-bg)';
                card.style.color = 'var(--text-primary)';
            } else {
                card.style.backgroundColor = 'var(--card-bg)';
                card.style.color = 'var(--text-primary)';
            }
        });
    }

    themeAcademicProfile(theme) {
        // Academic Profile specific theme adjustments
        const uploadCard = document.querySelector('.upload-card');
        if (uploadCard) {
            uploadCard.style.backgroundColor = 'var(--card-bg)';
            uploadCard.style.color = 'var(--text-primary)';
        }
    }

    themeCareerExploration(theme) {
        // Career Exploration specific theme adjustments
        const cards = document.querySelectorAll('.card');
        cards.forEach(card => {
            card.style.backgroundColor = 'var(--card-bg)';
            card.style.color = 'var(--text-primary)';
        });
    }

    themeSkillAssessment(theme) {
        // Skill Assessment specific theme adjustments
        const containers = document.querySelectorAll('.container, .card');
        containers.forEach(container => {
            container.style.backgroundColor = 'var(--card-bg)';
            container.style.color = 'var(--text-primary)';
        });
    }

    themeProgressTracking(theme) {
        // Progress Tracking specific theme adjustments
        const progressCards = document.querySelectorAll('.progress-card, .card');
        progressCards.forEach(card => {
            card.style.backgroundColor = 'var(--card-bg)';
            card.style.color = 'var(--text-primary)';
        });
    }

    themeExams(theme) {
        // Exams specific theme adjustments
        const examCards = document.querySelectorAll('.card, .exam-card');
        examCards.forEach(card => {
            card.style.backgroundColor = 'var(--card-bg)';
            card.style.color = 'var(--text-primary)';
        });
    }

    themeFeedback(theme) {
        // Feedback specific theme adjustments
        const feedbackCards = document.querySelectorAll('.card, .feedback-card');
        feedbackCards.forEach(card => {
            card.style.backgroundColor = 'var(--card-bg)';
            card.style.color = 'var(--text-primary)';
        });
    }

    toggleTheme() {
        const newTheme = this.currentTheme === 'light' ? 'dark' : 'light';
        this.applyTheme(newTheme);
    }

    notifyThemeChange(theme) {
        // Dispatch custom event for other components
        window.dispatchEvent(new CustomEvent('themeChanged', {
            detail: { theme: theme }
        }));

        // Update localStorage to sync across tabs
        localStorage.setItem('theme', theme);
    }

    // Public method to get current theme
    getCurrentTheme() {
        return this.currentTheme;
    }

    // Public method to set theme
    setTheme(theme) {
        if (theme === 'light' || theme === 'dark') {
            this.applyTheme(theme);
        }
    }
}

// Initialize global theme manager when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Create global theme manager instance
    window.globalThemeManager = new GlobalThemeManager();
    
    // Make it available globally
    window.unifiedThemeManager = window.globalThemeManager;
    
    console.log('Global Theme Manager initialized with theme:', window.globalThemeManager.getCurrentTheme());
});

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = GlobalThemeManager;
}
