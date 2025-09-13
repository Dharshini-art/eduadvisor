// Unified Theme Manager for EduAdvisor
class UnifiedThemeManager {
    constructor() {
        this.currentTheme = this.loadTheme();
        this.themeChangeCallbacks = [];
        this.init();
    }

    init() {
        this.applyTheme(this.currentTheme);
        this.setupThemeToggle();
        this.setupStorageListener();
    }

    loadTheme() {
        return localStorage.getItem('eduadvisor_theme') || 'light';
    }

    applyTheme(theme) {
        // Apply to document elements with null checks
        if (document.body) {
            document.body.setAttribute('data-theme', theme);
        }
        if (document.documentElement) {
            document.documentElement.setAttribute('data-theme', theme);
            document.documentElement.classList.toggle('dark', theme === 'dark');
        }
        
        // Update theme icon if exists
        this.updateThemeIcon(theme);
        
        // Update theme toggle if exists
        this.updateThemeToggle(theme);
        
        // Apply custom CSS variables for consistent theming
        this.applyCustomThemeVariables(theme);
        
        this.currentTheme = theme;
        localStorage.setItem('eduadvisor_theme', theme);
        
        // Notify all callbacks
        this.themeChangeCallbacks.forEach(callback => callback(theme));
    }

    applyCustomThemeVariables(theme) {
        const root = document.documentElement;
        
        if (theme === 'dark') {
            root.style.setProperty('--bg-primary', 'linear-gradient(135deg, #1a202c 0%, #2d3748 100%)');
            root.style.setProperty('--bg-secondary', 'rgba(26, 32, 44, 0.95)');
            root.style.setProperty('--text-primary', '#f7fafc');
            root.style.setProperty('--text-secondary', '#e2e8f0');
            root.style.setProperty('--sidebar-bg', 'linear-gradient(180deg, #1a202c 0%, #2d3748 100%)');
            root.style.setProperty('--sidebar-text', '#f7fafc');
            root.style.setProperty('--card-bg', '#2d3748');
            root.style.setProperty('--card-border', '#4a5568');
            root.style.setProperty('--input-bg', '#4a5568');
            root.style.setProperty('--input-border', '#4a5568');
        } else {
            root.style.setProperty('--bg-primary', 'linear-gradient(135deg, #ff6b35 0%, #f7931e 100%)');
            root.style.setProperty('--bg-secondary', 'rgba(255, 255, 255, 0.95)');
            root.style.setProperty('--text-primary', '#1a202c');
            root.style.setProperty('--text-secondary', '#4a5568');
            root.style.setProperty('--sidebar-bg', 'linear-gradient(180deg, #2c3e50 0%, #34495e 100%)');
            root.style.setProperty('--sidebar-text', '#ecf0f1');
            root.style.setProperty('--card-bg', '#ffffff');
            root.style.setProperty('--card-border', '#e2e8f0');
            root.style.setProperty('--input-bg', '#ffffff');
            root.style.setProperty('--input-border', '#e2e8f0');
        }
    }

    updateThemeIcon(theme) {
        const themeIcon = document.getElementById('theme-icon');
        if (themeIcon) {
            if (theme === 'dark') {
                themeIcon.className = 'fas fa-moon text-blue-400';
            } else {
                themeIcon.className = 'fas fa-sun text-yellow-400';
            }
        }
    }

    updateThemeToggle(theme) {
        const themeToggle = document.getElementById('theme-toggle');
        if (themeToggle) {
            if (theme === 'dark') {
                themeToggle.classList.add('active');
            } else {
                themeToggle.classList.remove('active');
            }
        }
    }

    toggleTheme() {
        const newTheme = this.currentTheme === 'light' ? 'dark' : 'light';
        this.applyTheme(newTheme);
    }

    setupThemeToggle() {
        // Add event listener for theme toggle button
        const themeToggle = document.getElementById('theme-toggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', () => {
                this.toggleTheme();
            });
        }
        
        // Also setup global toggleTheme function
        window.toggleTheme = () => {
            this.toggleTheme();
        };
    }

    setupStorageListener() {
        // Listen for theme changes from other tabs/windows
        window.addEventListener('storage', (e) => {
            if (e.key === 'eduadvisor_theme' && e.newValue !== this.currentTheme) {
                this.applyTheme(e.newValue);
            }
        });
    }

    // Method to register theme change callbacks
    onThemeChange(callback) {
        this.themeChangeCallbacks.push(callback);
    }

    // Method to remove theme change callbacks
    offThemeChange(callback) {
        const index = this.themeChangeCallbacks.indexOf(callback);
        if (index > -1) {
            this.themeChangeCallbacks.splice(index, 1);
        }
    }

    // Get current theme
    getCurrentTheme() {
        return this.currentTheme;
    }

    // Force theme refresh (useful for dynamic content)
    refreshTheme() {
        this.applyTheme(this.currentTheme);
    }
}


// Initialize global instances
window.unifiedThemeManager = new UnifiedThemeManager();

// Ensure theme is applied on page load
document.addEventListener('DOMContentLoaded', function() {
    if (window.unifiedThemeManager) {
        window.unifiedThemeManager.applyTheme(window.unifiedThemeManager.currentTheme);
    }
});

// Export for use in other scripts
window.UnifiedThemeManager = UnifiedThemeManager;
