/**
 * Enhanced Screen Tracker
 * Advanced screen time tracking with real-time analytics and detailed insights
 */

class EnhancedScreenTracker {
    constructor() {
        this.currentScreen = null;
        this.startTime = null;
        this.sessionData = {
            totalTime: 0,
            screens: {},
            interactions: 0,
            scrollEvents: 0,
            clickEvents: 0,
            keyboardEvents: 0,
            sessionStart: Date.now(),
            lastActivity: Date.now()
        };
        this.isActive = false;
        this.activityTimeout = null;
        this.heartbeatInterval = null;
        this.analytics = {
            dailyStats: {},
            weeklyStats: {},
            monthlyStats: {},
            screenPatterns: {},
            peakHours: {},
            engagementMetrics: {}
        };
        
        this.init();
    }

    init() {
        this.loadStoredData();
        this.setupEventListeners();
        this.startHeartbeat();
        this.trackScreenVisit(window.location.pathname);
        this.isActive = true;
        
        // Make it globally available
        window.enhancedScreenTracker = this;
        
        console.log('Enhanced Screen Tracker initialized');
    }

    setupEventListeners() {
        // Track page visibility changes
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.pauseTracking();
            } else {
                this.resumeTracking();
            }
        });

        // Track user interactions
        document.addEventListener('click', () => {
            this.sessionData.clickEvents++;
            this.updateLastActivity();
        });

        document.addEventListener('scroll', () => {
            this.sessionData.scrollEvents++;
            this.updateLastActivity();
        });

        document.addEventListener('keydown', () => {
            this.sessionData.keyboardEvents++;
            this.updateLastActivity();
        });

        // Track page unload
        window.addEventListener('beforeunload', () => {
            this.endCurrentScreen();
            this.saveData();
        });

        // Track focus/blur
        window.addEventListener('focus', () => {
            this.resumeTracking();
        });

        window.addEventListener('blur', () => {
            this.pauseTracking();
        });
    }

    trackScreenVisit(screenName) {
        const now = Date.now();
        
        // End previous screen if exists
        if (this.currentScreen && this.startTime) {
            this.endCurrentScreen();
        }

        // Start tracking new screen
        this.currentScreen = screenName;
        this.startTime = now;
        
        // Initialize screen data if not exists
        if (!this.sessionData.screens[screenName]) {
            this.sessionData.screens[screenName] = {
                visits: 0,
                totalTime: 0,
                avgTime: 0,
                lastVisit: null,
                interactions: 0,
                scrollEvents: 0,
                clickEvents: 0,
                keyboardEvents: 0
            };
        }

        // Update screen data
        this.sessionData.screens[screenName].visits++;
        this.sessionData.screens[screenName].lastVisit = now;
        
        // Update analytics
        this.updateAnalytics(screenName);
        
        console.log(`Tracking screen: ${screenName}`);
    }

    endCurrentScreen() {
        if (this.currentScreen && this.startTime) {
            const timeSpent = Date.now() - this.startTime;
            this.sessionData.screens[this.currentScreen].totalTime += timeSpent;
            this.sessionData.screens[this.currentScreen].avgTime = 
                this.sessionData.screens[this.currentScreen].totalTime / 
                this.sessionData.screens[this.currentScreen].visits;
            
            this.sessionData.totalTime += timeSpent;
            
            console.log(`Ended tracking ${this.currentScreen}: ${Math.round(timeSpent / 1000)}s`);
        }
    }

    pauseTracking() {
        if (this.isActive && this.currentScreen && this.startTime) {
            this.endCurrentScreen();
            this.isActive = false;
            console.log('Tracking paused');
        }
    }

    resumeTracking() {
        if (!this.isActive) {
            this.isActive = true;
            this.trackScreenVisit(window.location.pathname);
            console.log('Tracking resumed');
        }
    }

    updateLastActivity() {
        this.sessionData.lastActivity = Date.now();
        this.sessionData.interactions++;
        
        if (this.currentScreen) {
            this.sessionData.screens[this.currentScreen].interactions++;
        }
    }

    startHeartbeat() {
        this.heartbeatInterval = setInterval(() => {
            if (this.isActive) {
                this.updateLastActivity();
                this.saveData();
            }
        }, 30000); // Save every 30 seconds
    }

    updateAnalytics(screenName) {
        const now = new Date();
        const dateKey = now.toISOString().split('T')[0];
        const hour = now.getHours();
        const dayOfWeek = now.getDay();

        // Daily stats
        if (!this.analytics.dailyStats[dateKey]) {
            this.analytics.dailyStats[dateKey] = {
                totalTime: 0,
                screens: {},
                interactions: 0,
                sessions: 0
            };
        }

        // Weekly stats
        const weekStart = new Date(now);
        weekStart.setDate(now.getDate() - dayOfWeek);
        const weekKey = weekStart.toISOString().split('T')[0];
        if (!this.analytics.weeklyStats[weekKey]) {
            this.analytics.weeklyStats[weekKey] = {
                totalTime: 0,
                screens: {},
                interactions: 0,
                sessions: 0
            };
        }

        // Monthly stats
        const monthKey = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
        if (!this.analytics.monthlyStats[monthKey]) {
            this.analytics.monthlyStats[monthKey] = {
                totalTime: 0,
                screens: {},
                interactions: 0,
                sessions: 0
            };
        }

        // Peak hours
        if (!this.analytics.peakHours[hour]) {
            this.analytics.peakHours[hour] = 0;
        }
        this.analytics.peakHours[hour]++;

        // Screen patterns
        if (!this.analytics.screenPatterns[screenName]) {
            this.analytics.screenPatterns[screenName] = {
                frequency: 0,
                avgTime: 0,
                lastVisit: null
            };
        }
        this.analytics.screenPatterns[screenName].frequency++;
    }

    getScreenTime(screenName) {
        return this.sessionData.screens[screenName]?.totalTime || 0;
    }

    getTotalTime() {
        return this.sessionData.totalTime;
    }

    getScreenStats() {
        return this.sessionData.screens;
    }

    getAnalytics() {
        return this.analytics;
    }

    getProgressData() {
        const screens = Object.keys(this.sessionData.screens);
        const screenStats = screens.map(screen => ({
            screen_name: screen,
            total_time: this.sessionData.screens[screen].totalTime,
            visits: this.sessionData.screens[screen].visits,
            avg_time: this.sessionData.screens[screen].avgTime,
            interactions: this.sessionData.screens[screen].interactions,
            engagement_score: this.calculateEngagementScore(screen)
        }));

        return {
            total_time: this.sessionData.totalTime,
            screen_stats: screenStats,
            total_interactions: this.sessionData.interactions,
            session_start: this.sessionData.sessionStart,
            last_activity: this.sessionData.lastActivity
        };
    }

    getEngagementInsights() {
        const totalTime = this.sessionData.totalTime;
        const totalSessions = Object.keys(this.sessionData.screens).length;
        
        // Calculate engagement level
        let engagementLevel = 'low';
        if (totalTime > 3600000) { // 1 hour
            engagementLevel = 'high';
        } else if (totalTime > 1800000) { // 30 minutes
            engagementLevel = 'medium';
        }

        // Find most engaged screen
        const screens = Object.keys(this.sessionData.screens);
        const mostEngagedScreen = screens.reduce((max, current) => {
            const currentTime = this.sessionData.screens[current].totalTime;
            const maxTime = this.sessionData.screens[max]?.totalTime || 0;
            return currentTime > maxTime ? current : max;
        }, screens[0] || 'dashboard');

        // Calculate average session duration
        const averageSessionDuration = totalSessions > 0 ? totalTime / totalSessions : 0;

        return {
            total_time_spent: totalTime,
            total_sessions: totalSessions,
            engagement_level: engagementLevel,
            most_engaged_screen: {
                screen_name: mostEngagedScreen,
                total_time: this.sessionData.screens[mostEngagedScreen]?.totalTime || 0
            },
            average_session_duration: averageSessionDuration,
            recent_activity: this.getRecentActivity(10),
            engagement_metrics: this.getEngagementMetrics()
        };
    }

    getRecentActivity(limit = 10) {
        const screens = Object.keys(this.sessionData.screens);
        return screens
            .map(screen => ({
                screen,
                ...this.sessionData.screens[screen]
            }))
            .sort((a, b) => b.lastVisit - a.lastVisit)
            .slice(0, limit);
    }

    getEngagementMetrics() {
        const totalInteractions = this.sessionData.interactions;
        const totalTime = this.sessionData.totalTime;
        const totalScreens = Object.keys(this.sessionData.screens).length;

        return {
            avgTimePerScreen: totalScreens > 0 ? totalTime / totalScreens : 0,
            interactionsPerMinute: totalTime > 0 ? (totalInteractions / totalTime) * 60000 : 0,
            screensPerSession: totalScreens,
            engagementScore: this.calculateEngagementScore(),
            sessionDuration: Date.now() - this.sessionData.sessionStart
        };
    }

    calculateEngagementScore() {
        const timeScore = Math.min(this.sessionData.totalTime / 300000, 1) * 40; // Max 40 points for time
        const interactionScore = Math.min(this.sessionData.interactions / 50, 1) * 30; // Max 30 points for interactions
        const screenScore = Math.min(Object.keys(this.sessionData.screens).length / 10, 1) * 30; // Max 30 points for screens
        
        return Math.round(timeScore + interactionScore + screenScore);
    }

    exportData() {
        return {
            sessionData: this.sessionData,
            analytics: this.analytics,
            exportTime: new Date().toISOString()
        };
    }

    saveData() {
        try {
            const data = {
                sessionData: this.sessionData,
                analytics: this.analytics,
                lastSaved: Date.now()
            };
            localStorage.setItem('enhancedScreenTracker', JSON.stringify(data));
        } catch (error) {
            console.error('Error saving screen tracker data:', error);
        }
    }

    loadStoredData() {
        try {
            const stored = localStorage.getItem('enhancedScreenTracker');
            if (stored) {
                const data = JSON.parse(stored);
                this.sessionData = { ...this.sessionData, ...data.sessionData };
                this.analytics = { ...this.analytics, ...data.analytics };
            }
        } catch (error) {
            console.error('Error loading screen tracker data:', error);
        }
    }

    reset() {
        this.sessionData = {
            totalTime: 0,
            screens: {},
            interactions: 0,
            scrollEvents: 0,
            clickEvents: 0,
            keyboardEvents: 0,
            sessionStart: Date.now(),
            lastActivity: Date.now()
        };
        this.analytics = {
            dailyStats: {},
            weeklyStats: {},
            monthlyStats: {},
            screenPatterns: {},
            peakHours: {},
            engagementMetrics: {}
        };
        this.saveData();
    }

    // Method to add sample data for testing
    addSampleData() {
        const sampleScreens = [
            'dashboard',
            'skill-assessment',
            'career-exploration',
            'academic-profile',
            'exams',
            'progress-tracking'
        ];

        sampleScreens.forEach(screen => {
            if (!this.sessionData.screens[screen]) {
                this.sessionData.screens[screen] = {
                    visits: Math.floor(Math.random() * 10) + 1,
                    totalTime: Math.floor(Math.random() * 300000) + 60000,
                    avgTime: 0,
                    lastVisit: Date.now() - Math.floor(Math.random() * 86400000),
                    interactions: Math.floor(Math.random() * 50) + 10,
                    scrollEvents: Math.floor(Math.random() * 20) + 5,
                    clickEvents: Math.floor(Math.random() * 30) + 5,
                    keyboardEvents: Math.floor(Math.random() * 15) + 2
                };
                this.sessionData.screens[screen].avgTime = 
                    this.sessionData.screens[screen].totalTime / 
                    this.sessionData.screens[screen].visits;
            }
        });

        this.sessionData.totalTime = Object.values(this.sessionData.screens)
            .reduce((total, screen) => total + screen.totalTime, 0);
        this.sessionData.interactions = Object.values(this.sessionData.screens)
            .reduce((total, screen) => total + screen.interactions, 0);

        this.saveData();
        console.log('Sample data added to enhanced screen tracker');
    }

    // Method to check if there's any data
    hasData() {
        return Object.keys(this.sessionData.screens).length > 0;
    }

    // Method to get current screen time for real-time updates
    getCurrentScreenTime() {
        if (this.currentScreen && this.startTime && this.isActive) {
            return Date.now() - this.startTime;
        }
        return 0;
    }
}

// Initialize the enhanced screen tracker when the DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    if (!window.enhancedScreenTracker) {
        window.enhancedScreenTracker = new EnhancedScreenTracker();
    }
});

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = EnhancedScreenTracker;
}
