// Global Progress Tracker for EduAdvisor
class GlobalProgressTracker {
    constructor() {
        this.sessionData = this.loadSessionData();
        this.currentScreen = this.getCurrentScreenName();
        this.startTime = Date.now();
        this.init();
    }

    init() {
        this.trackScreenEntry();
        this.setupVisibilityTracking();
        this.setupActivityTracking();
        this.saveProgressData();
    }

    getCurrentScreenName() {
        const path = window.location.pathname;
        if (path.includes('academic-profile')) return 'academic-profile';
        if (path.includes('career-exploration')) return 'career-exploration';
        if (path.includes('exams')) return 'entrance-exams';
        if (path.includes('skill-assessment')) return 'skill-assessment';
        if (path.includes('progress-tracking')) return 'progress-tracking';
        if (path.includes('feedback')) return 'feedback';
        if (path.includes('dashboard')) return 'dashboard';
        return 'home';
    }

    loadSessionData() {
        const data = localStorage.getItem('eduadvisor_progress_data');
        return data ? JSON.parse(data) : {
            sessions: [],
            screenStats: {},
            dailyTotals: {},
            totalTime: 0,
            totalSessions: 0,
            recentActivity: []
        };
    }

    trackScreenEntry() {
        const sessionId = this.generateSessionId();
        const session = {
            id: sessionId,
            screen: this.currentScreen,
            startTime: this.startTime,
            endTime: null,
            interactions: 0,
            scrollEvents: 0,
            clickEvents: 0
        };

        this.sessionData.sessions.push(session);
        this.updateScreenStats(this.currentScreen, this.startTime);
        this.addRecentActivity('screen_visit', this.currentScreen);
    }

    generateSessionId() {
        return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    }

    updateScreenStats(screenName, startTime) {
        if (!this.sessionData.screenStats[screenName]) {
            this.sessionData.screenStats[screenName] = {
                totalTime: 0,
                visits: 0,
                avgTime: 0,
                totalInteractions: 0,
                lastVisit: null
            };
        }

        const stats = this.sessionData.screenStats[screenName];
        stats.visits++;
        stats.lastVisit = new Date().toISOString();
    }

    setupVisibilityTracking() {
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.pauseTracking();
            } else {
                this.resumeTracking();
            }
        });

        window.addEventListener('beforeunload', () => {
            this.endCurrentSession();
        });
    }

    setupActivityTracking() {
        // Track clicks
        document.addEventListener('click', (e) => {
            this.recordInteraction('click');
            // Track specific interactions
            if (e.target.tagName === 'BUTTON' || e.target.tagName === 'A') {
                this.addRecentActivity('button_click', e.target.textContent || e.target.title || 'Button');
            }
        });

        // Track scrolls
        let scrollTimeout;
        window.addEventListener('scroll', () => {
            clearTimeout(scrollTimeout);
            scrollTimeout = setTimeout(() => {
                this.recordInteraction('scroll');
            }, 150);
        });

        // Track keyboard activity
        document.addEventListener('keydown', () => {
            this.recordInteraction('keyboard');
        });

        // Track form submissions
        document.addEventListener('submit', (e) => {
            this.addRecentActivity('form_submit', e.target.id || 'Form');
        });
    }

    recordInteraction(type) {
        const currentSession = this.getCurrentSession();
        if (currentSession) {
            currentSession.interactions++;
            if (type === 'click') currentSession.clickEvents++;
            if (type === 'scroll') currentSession.scrollEvents++;
        }
    }

    addRecentActivity(type, description) {
        const activity = {
            type: type,
            description: description,
            screen: this.currentScreen,
            timestamp: new Date().toISOString(),
            time: new Date().toLocaleTimeString()
        };

        this.sessionData.recentActivity.unshift(activity);
        // Keep only last 20 activities
        this.sessionData.recentActivity = this.sessionData.recentActivity.slice(0, 20);
    }

    getCurrentSession() {
        return this.sessionData.sessions[this.sessionData.sessions.length - 1];
    }

    pauseTracking() {
        const currentSession = this.getCurrentSession();
        if (currentSession && !currentSession.paused) {
            currentSession.paused = true;
            currentSession.pauseTime = Date.now();
        }
    }

    resumeTracking() {
        const currentSession = this.getCurrentSession();
        if (currentSession && currentSession.paused) {
            const pauseDuration = Date.now() - currentSession.pauseTime;
            currentSession.startTime += pauseDuration;
            currentSession.paused = false;
        }
    }

    endCurrentSession() {
        const currentSession = this.getCurrentSession();
        if (currentSession) {
            currentSession.endTime = Date.now();
            const sessionDuration = currentSession.endTime - currentSession.startTime;
            
            // Update screen stats
            const screenStats = this.sessionData.screenStats[currentSession.screen];
            if (screenStats) {
                screenStats.totalTime += sessionDuration;
                screenStats.totalInteractions += currentSession.interactions;
                screenStats.avgTime = screenStats.totalTime / screenStats.visits;
            }

            // Update daily totals
            this.updateDailyTotals(sessionDuration, currentSession.interactions);
            
            // Save the updated data
            this.saveProgressData();
        }
    }

    updateDailyTotals(sessionDuration, interactions) {
        const today = new Date().toISOString().split('T')[0];
        if (!this.sessionData.dailyTotals[today]) {
            this.sessionData.dailyTotals[today] = {
                totalTime: 0,
                totalInteractions: 0,
                sessions: 0
            };
        }

        this.sessionData.dailyTotals[today].totalTime += sessionDuration;
        this.sessionData.dailyTotals[today].totalInteractions += interactions;
        this.sessionData.dailyTotals[today].sessions++;
    }

    saveProgressData() {
        localStorage.setItem('eduadvisor_progress_data', JSON.stringify(this.sessionData));
    }

    getProgressData() {
        this.endCurrentSession();
        this.saveProgressData();
        return this.processProgressData();
    }

    processProgressData() {
        const screenStats = Object.entries(this.sessionData.screenStats).map(([screenName, stats]) => ({
            screen_name: screenName,
            total_time: stats.totalTime,
            avg_time: stats.avgTime,
            visits: stats.visits,
            total_interactions: stats.totalInteractions
        }));

        const dailyTotals = Object.entries(this.sessionData.dailyTotals)
            .sort(([a], [b]) => new Date(a) - new Date(b))
            .slice(-7) // Last 7 days
            .map(([date, totals]) => ({
                date: date,
                total_time: totals.totalTime,
                total_interactions: totals.totalInteractions
            }));

        return {
            screen_stats: screenStats,
            daily_totals: dailyTotals,
            total_sessions: this.sessionData.sessions.length,
            total_time_spent: Object.values(this.sessionData.screenStats)
                .reduce((sum, stats) => sum + stats.totalTime, 0),
            recent_activity: this.sessionData.recentActivity.slice(0, 10)
        };
    }

    getEngagementInsights() {
        const data = this.processProgressData();
        const totalTime = data.total_time_spent;
        const totalSessions = data.total_sessions;
        
        // Calculate engagement level
        let engagementLevel = 'low';
        if (totalTime > 3600000) { // 1 hour
            engagementLevel = 'high';
        } else if (totalTime > 1800000) { // 30 minutes
            engagementLevel = 'medium';
        }

        // Find most engaged screen
        const mostEngagedScreen = data.screen_stats.reduce((max, current) => 
            current.total_time > max.total_time ? current : max, 
            data.screen_stats[0] || { total_time: 0 }
        );

        // Calculate average session duration
        const averageSessionDuration = totalSessions > 0 ? totalTime / totalSessions : 0;

        return {
            total_time_spent: totalTime,
            total_sessions: totalSessions,
            engagement_level: engagementLevel,
            most_engaged_screen: mostEngagedScreen,
            average_session_duration: averageSessionDuration,
            recent_activity: data.recent_activity
        };
    }

    getRecentActivity() {
        return this.sessionData.recentActivity.slice(0, 10);
    }
}

// Global theme management
class GlobalThemeManager {
    constructor() {
        this.currentTheme = this.loadTheme();
        this.init();
    }

    init() {
        this.applyTheme(this.currentTheme);
        this.setupThemeToggle();
    }

    loadTheme() {
        return localStorage.getItem('eduadvisor_theme') || 'light';
    }

    applyTheme(theme) {
        // If body is not yet available (script loaded in <head>), defer until DOM ready
        if (!document.body) {
            document.addEventListener('DOMContentLoaded', () => this.applyTheme(theme), { once: true });
            return;
        }

        document.body.setAttribute('data-theme', theme);
        if (document.documentElement) {
            document.documentElement.setAttribute('data-theme', theme);
        }
        
        // Update theme icon if exists
        const themeIcon = document.getElementById('theme-icon');
        if (themeIcon) {
            if (theme === 'dark') {
                themeIcon.className = 'fas fa-moon text-blue-400';
            } else {
                themeIcon.className = 'fas fa-sun text-yellow-400';
            }
        }

        // Update theme toggle if exists
        const themeToggle = document.getElementById('theme-toggle');
        if (themeToggle) {
            if (theme === 'dark') {
                themeToggle.classList.add('active');
            } else {
                themeToggle.classList.remove('active');
            }
        }

        this.currentTheme = theme;
        localStorage.setItem('eduadvisor_theme', theme);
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
}

// Initialize global instances
window.globalProgressTracker = new GlobalProgressTracker();
window.globalThemeManager = new GlobalThemeManager();

// Ensure theme is applied on page load
document.addEventListener('DOMContentLoaded', function() {
    if (window.globalThemeManager) {
        window.globalThemeManager.applyTheme(window.globalThemeManager.currentTheme);
        window.globalThemeManager.setupThemeToggle();
    }
});

// Export for use in other scripts
window.GlobalProgressTracker = GlobalProgressTracker;
window.GlobalThemeManager = GlobalThemeManager;
