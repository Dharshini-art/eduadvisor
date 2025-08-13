from flask import Flask, render_template_string, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime
from functools import wraps
import json
import requests
import time

# --- Flask App and Database Setup ---
app = Flask(__name__)
# IMPORTANT: Use a secure, complex secret key in a production environment
app.secret_key = 'your_secret_key_here_change_in_production'

# Database setup
DATABASE = 'eduadvisor.db'

def get_db_connection():
    """Establishes and returns a database connection."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    return conn

def init_db():
    """Initialize the database with user table"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # The line below, 'cursor.execute('DROP TABLE IF EXISTS users')',
    # was causing all user data to be deleted every time the server started.
    # We have removed it to ensure user data is persistent.
    
    # Create users table if it doesn't exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_staff BOOLEAN DEFAULT 0,
            is_superuser BOOLEAN DEFAULT 0,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            email TEXT NOT NULL,
            feedback_text TEXT NOT NULL,
            rating INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    conn.commit()
    conn.close()

# --- HTML Templates (as Python strings) ---

# Splash screen to redirect to login
SPLASH_SCREEN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor - Loading</title>
    <!-- Tailwind CSS CDN for modern, responsive styling -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Load Inter font for a clean, modern look -->
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap">
    <style>
        body {
            font-family: 'Inter', sans-serif;
        }
        /* Custom animation for the logo - gentle floating effect */
        @keyframes float {
            0% { transform: translateY(0px) scale(1); }
            50% { transform: translateY(-10px) scale(1.02); }
            100% { transform: translateY(0px) scale(1); }
        }
        .animate-float {
            animation: float 3s ease-in-out infinite;
        }
        /* Subtle glow effect for the logo */
        .logo-glow {
            box-shadow: 0 0 40px rgba(139, 92, 246, 0.3);
        }
        /* Text fade-in animation */
        @keyframes fadeInUp {
            0% { opacity: 0; transform: translateY(20px); }
            100% { opacity: 1; transform: translateY(0); }
        }
        .animate-fade-in {
            animation: fadeInUp 1s ease-out 0.5s both;
        }
        /* Background gradient animation */
        @keyframes gradientShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        .animated-bg-dark {
            background: linear-gradient(-45deg, #000000, #1a1a1a, #2d2d2d, #000000);
            background-size: 400% 400%;
            animation: gradientShift 8s ease infinite;
        }
        .animated-bg-light {
            background: linear-gradient(-45deg, #ffffff, #f0f0f0, #e0e0e0, #ffffff);
            background-size: 400% 400%;
            animation: gradientShift 8s ease infinite;
        }
        /* Theme toggle button */
        .toggle-btn {
            transition: all 0.3s ease;
        }
        .toggle-btn:hover {
            transform: scale(1.1);
        }
    </style>
</head>
<body class="animated-bg-dark text-white flex items-center justify-center min-h-screen overflow-hidden transition-all duration-500" id="body">
    <!-- Theme Toggle Button -->
    <button onclick="toggleTheme()" class="fixed top-6 right-6 z-20 p-3 rounded-full bg-gray-800 dark:bg-gray-200 text-white dark:text-gray-800 toggle-btn shadow-lg" id="themeToggle">
        🌙
    </button>
    
    <!-- Decorative background elements -->
    <div class="absolute inset-0 overflow-hidden">
        <div class="absolute top-1/4 left-1/4 w-96 h-96 bg-purple-500 rounded-full mix-blend-multiply filter blur-xl opacity-10 animate-pulse transition-opacity duration-500" id="bg1"></div>
        <div class="absolute top-3/4 right-1/4 w-96 h-96 bg-blue-500 rounded-full mix-blend-multiply filter blur-xl opacity-10 animate-pulse transition-opacity duration-500" style="animation-delay: 2s;" id="bg2"></div>
        <div class="absolute bottom-1/4 left-1/2 w-96 h-96 bg-indigo-500 rounded-full mix-blend-multiply filter blur-xl opacity-10 animate-pulse transition-opacity duration-500" style="animation-delay: 4s;" id="bg3"></div>
    </div>
    
    <!-- Main container for the splash screen content -->
    <div class="text-center relative z-10">
        <!-- Logo image with enhanced styling -->
        <div class="mb-12">
            <img src="static/images/logo.png" alt="EduAdvisor App Logo" class="h-96 w-96 md:h-[28rem] md:w-[28rem] mx-auto rounded-full logo-glow animate-float">
        </div>
        
        <!-- Enhanced tagline with gradient text -->
        <p class="mt-6 text-xl md:text-2xl font-light tracking-wide text-transparent bg-clip-text bg-gradient-to-r from-purple-400 to-blue-400 animate-fade-in" style="animation-delay: 1s;">
            Your Path to Success
        </p>
        
        <!-- Loading indicator -->
        <div class="mt-10 animate-fade-in" style="animation-delay: 1.5s;">
            <div class="flex justify-center space-x-2">
                <div class="w-3 h-3 bg-purple-400 rounded-full animate-bounce"></div>
                <div class="w-3 h-3 bg-purple-400 rounded-full animate-bounce" style="animation-delay: 0.1s;"></div>
                <div class="w-3 h-3 bg-purple-400 rounded-full animate-bounce" style="animation-delay: 0.2s;"></div>
            </div>
            <p class="mt-4 text-sm text-gray-400 tracking-widest transition-colors duration-500" id="loadingText">LOADING</p>
        </div>
    </div>

    <script>
        let isDarkMode = true;
        
        function toggleTheme() {
            const body = document.getElementById('body');
            const themeToggle = document.getElementById('themeToggle');
            const loadingText = document.getElementById('loadingText');
            
            if (isDarkMode) {
                // Switch to light mode
                body.className = 'animated-bg-light text-gray-800 flex items-center justify-center min-h-screen overflow-hidden transition-all duration-500';
                themeToggle.innerHTML = '☀';
                themeToggle.className = 'fixed top-6 right-6 z-20 p-3 rounded-full bg-gray-200 text-gray-800 toggle-btn shadow-lg';
                loadingText.className = 'mt-4 text-sm text-gray-600 tracking-widest transition-colors duration-500';
                isDarkMode = false;
            } else {
                // Switch to dark mode
                body.className = 'animated-bg-dark text-white flex items-center justify-center min-h-screen overflow-hidden transition-all duration-500';
                themeToggle.innerHTML = '🌙';
                themeToggle.className = 'fixed top-6 right-6 z-20 p-3 rounded-full bg-gray-800 text-white toggle-btn shadow-lg';
                loadingText.className = 'mt-4 text-sm text-gray-400 tracking-widest transition-colors duration-500';
                isDarkMode = true;
            }
        }
        
        // Use a simple JavaScript function to simulate a loading period.
        // After 5 seconds, it will redirect the user.
        window.onload = function() {
            setTimeout(function() {
                // This line has been updated to redirect to the /login route
                // defined in the Flask application.
                window.location.href = '/login';
            }, 5000); // 5000 milliseconds = 5 seconds
        };
    </script>
</body>
</html>
"""
# The complete login.html template with password visibility toggles and custom alerts
LOGIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Login / Sign Up - EduAdvisor</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for eye icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css" xintegrity="sha512-SnH5WK+bZxgPHs44uWIX+LLJAJ9/2PkPKZ5QiAj6Ta86w+fsb2TkcmfRyVX3pBnMFcV7oQPJkl9QevSCWr3W6A==" crossorigin="anonymous" referrerpolicy="no-referrer" />
    <script>
        tailwind.config = {
            darkMode: 'class',
            theme: {
                extend: {
                    colors: {
                        purple: {
                            400: '#a855f7',
                            500: '#9333ea',
                            600: '#7c3aed'
                        }
                    }
                }
            }
        }
    </script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
        body {
            font-family: 'Inter', sans-serif;
        }
    </style>
</head>
<body class="min-h-screen bg-gradient-to-br from-purple-400 via-pink-500 to-red-500 dark:from-gray-900 dark:via-purple-900 dark:to-violet-800 transition-all duration-300">
    <!-- Theme Toggle Button -->
    <div class="fixed top-4 right-4 z-50">
        <button id="themeToggle" class="p-3 rounded-full bg-white/20 backdrop-blur-sm border border-white/30 hover:bg-white/30 transition-all duration-300 shadow-lg">
            <svg id="sunIcon" class="w-6 h-6 text-yellow-400" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M10 2a1 1 0 011 1v1a1 1 0 11-2 0V3a1 1 0 011-1zm4 8a4 4 0 11-8 0 4 4 0 018 0zm-.464 4.95l.707.707a1 1 0 001.414-1.414l-.707-.707a1 1 0 00-1.414 1.414zm2.12-10.607a1 1 0 010 1.414l-.706.707a1 1 0 11-1.414-1.414l.707-.707a1 1 0 011.414 0zM17 11a1 1 0 100-2h-1a1 1 0 100 2h1zm-7 4a1 1 0 011 1v1a1 1 0 11-2 0v-1a1 1 0 011-1zM5.05 6.464A1 1 0 106.465 5.05l-.708-.707a1 1 0 00-1.414 1.414l.707.707zm1.414 8.486l-.707.707a1 1 0 01-1.414-1.414l.707-.707a1 1 0 011.414 1.414zM4 11a1 1 0 100-2H3a1 1 0 000 2h1z" clip-rule="evenodd"></path>
            </svg>
            <svg id="moonIcon" class="w-6 h-6 text-gray-300 hidden" fill="currentColor" viewBox="0 0 20 20">
                <path d="M17.293 13.293A8 8 0 016.707 2.707a8.001 8.001 0 1010.586 10.586z"></path>
            </svg>
        </button>
    </div>

    <!-- Main Container -->
    <div class="flex items-center justify-center min-h-screen px-4 py-8">
        <div class="w-full max-w-md">
            <!-- Login/Signup Toggle -->
            <div class="flex justify-center mb-6">
                <div class="bg-white/20 backdrop-blur-sm rounded-full p-1 border border-white/30">
                    <button id="loginTab" class="px-6 py-2 rounded-full text-white font-medium transition-all duration-300 bg-white/30">
                        Login
                    </button>
                    <button id="signupTab" class="px-6 py-2 rounded-full text-white font-medium transition-all duration-300">
                        Sign Up
                    </button>
                </div>
            </div>

            <!-- Card container for the form -->
            <div class="bg-white/10 dark:bg-gray-800/20 backdrop-blur-lg rounded-2xl shadow-2xl p-8 border border-white/20 dark:border-gray-700/30 transform transition-all duration-300 hover:scale-105">
                
                <!-- Custom Flash Message Container -->
                <div id="messageBox" class="hidden mb-4 p-4 rounded-xl text-sm text-center font-semibold animate-pulse-once"></div>

                <!-- Login Form -->
                <div id="loginForm">
                    <h2 class="text-3xl font-extrabold text-center text-white mb-2">Welcome Back</h2>
                    <p class="text-center text-white/70 mb-8">Sign in to your EduAdvisor account.</p>

                    <form action="/login" method="POST" class="space-y-6">
                        <!-- Email Input -->
                        <div>
                            <label for="email" class="block text-sm font-medium text-white/90">Email Address</label>
                            <input type="email" id="email" name="email" required
                                   class="mt-1 block w-full px-4 py-3 border border-white/20 rounded-xl shadow-sm focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white/10 backdrop-blur-sm text-white placeholder-white/50 transition-all duration-200">
                        </div>

                        <!-- Password Input -->
                        <div>
                            <label for="password" class="block text-sm font-medium text-white/90">Password</label>
                            <div class="relative">
                                <input type="password" id="password" name="password" required
                                       class="mt-1 block w-full px-4 py-3 border border-white/20 rounded-xl shadow-sm focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white/10 backdrop-blur-sm text-white placeholder-white/50 transition-all duration-200 pr-12">
                                <button type="button" id="togglePassword" class="absolute inset-y-0 right-0 pr-3 flex items-center text-white/70 cursor-pointer hover:text-white transition-colors">
                                    <i class="fa-solid fa-eye"></i>
                                </button>
                            </div>
                        </div>

                        

                        <!-- Sign In Button -->
                        <div>
                            <button type="submit"
                                    class="w-full flex justify-center py-3 px-4 border border-transparent rounded-xl shadow-sm text-lg font-bold text-white bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-purple-500 transition-all duration-300 transform hover:scale-105">
                                Sign In
                            </button>
                        </div>
                    </form>
                </div>

                <!-- Signup Form -->
                <div id="signupForm" class="hidden">
                    <h2 class="text-3xl font-extrabold text-center text-white mb-2">Create Account</h2>
                    <p class="text-center text-white/70 mb-8">Join the EduAdvisor community.</p>

                    <form action="/signup" method="POST" class="space-y-6">
                        <!-- Username Input -->
                        <div>
                            <label for="username" class="block text-sm font-medium text-white/90">Username</label>
                            <input type="text" id="username" name="username" required
                                   class="mt-1 block w-full px-4 py-3 border border-white/20 rounded-xl shadow-sm focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white/10 backdrop-blur-sm text-white placeholder-white/50 transition-all duration-200">
                        </div>

                        <!-- Email Input -->
                        <div>
                            <label for="signupEmail" class="block text-sm font-medium text-white/90">Email Address</label>
                            <input type="email" id="signupEmail" name="email" required
                                   class="mt-1 block w-full px-4 py-3 border border-white/20 rounded-xl shadow-sm focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white/10 backdrop-blur-sm text-white placeholder-white/50 transition-all duration-200">
                        </div>

                        <!-- Password Input -->
                        <div>
                            <label for="signupPassword" class="block text-sm font-medium text-white/90">Password</label>
                            <div class="relative">
                                <input type="password" id="signupPassword" name="password" required
                                       class="mt-1 block w-full px-4 py-3 border border-white/20 rounded-xl shadow-sm focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white/10 backdrop-blur-sm text-white placeholder-white/50 transition-all duration-200 pr-12">
                                <button type="button" id="toggleSignupPassword" class="absolute inset-y-0 right-0 pr-3 flex items-center text-white/70 cursor-pointer hover:text-white transition-colors">
                                    <i class="fa-solid fa-eye"></i>
                                </button>
                            </div>
                        </div>

                        <!-- Confirm Password Input -->
                        <div>
                            <label for="confirmPassword" class="block text-sm font-medium text-white/90">Confirm Password</label>
                            <div class="relative">
                                <input type="password" id="confirmPassword" name="confirm_password" required
                                       class="mt-1 block w-full px-4 py-3 border border-white/20 rounded-xl shadow-sm focus:ring-2 focus:ring-purple-500 focus:border-transparent bg-white/10 backdrop-blur-sm text-white placeholder-white/50 transition-all duration-200 pr-12">
                                <button type="button" id="toggleConfirmPassword" class="absolute inset-y-0 right-0 pr-3 flex items-center text-white/70 cursor-pointer hover:text-white transition-colors">
                                    <i class="fa-solid fa-eye"></i>
                                </button>
                            </div>
                        </div>

                        <!-- Sign Up Button -->
                        <div>
                            <button type="submit"
                                    class="w-full flex justify-center py-3 px-4 border border-transparent rounded-xl shadow-sm text-lg font-bold text-white bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-purple-500 transition-all duration-300 transform hover:scale-105">
                                Create Account
                            </button>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    </div>

    <script>
        /**
         * Toggles the theme between light and dark mode.
         * The theme preference is not persisted to comply with the environment.
         */
        const themeToggle = document.getElementById('themeToggle');
        const sunIcon = document.getElementById('sunIcon');
        const moonIcon = document.getElementById('moonIcon');
        
        // Default to light mode on page load
        const currentTheme = 'light';
        if (currentTheme === 'dark') {
            document.documentElement.classList.add('dark');
            sunIcon.classList.add('hidden');
            moonIcon.classList.remove('hidden');
        }
        
        themeToggle.addEventListener('click', () => {
            document.documentElement.classList.toggle('dark');
            sunIcon.classList.toggle('hidden');
            moonIcon.classList.toggle('hidden');
        });

        /**
         * Manages the tab switching between the login and signup forms.
         */
        const loginTab = document.getElementById('loginTab');
        const signupTab = document.getElementById('signupTab');
        const loginForm = document.getElementById('loginForm');
        const signupForm = document.getElementById('signupForm');

        loginTab.addEventListener('click', () => {
            loginTab.classList.add('bg-white/30');
            signupTab.classList.remove('bg-white/30');
            loginForm.classList.remove('hidden');
            signupForm.classList.add('hidden');
        });

        signupTab.addEventListener('click', () => {
            signupTab.classList.add('bg-white/30');
            loginTab.classList.remove('bg-white/30');
            signupForm.classList.remove('hidden');
            loginForm.classList.add('hidden');
        });

        /**
         * Reusable function to display a custom flash message.
         * @param {string} message The message to display.
         * @param {string} type The type of message ('success', 'error', 'info').
         */
        function showMessage(message, type = 'info') {
            const messageBox = document.getElementById('messageBox');
            messageBox.textContent = message;
            messageBox.className = 'mb-4 p-4 rounded-xl text-sm text-center font-semibold animate-pulse-once'; // Reset classes

            switch (type) {
                case 'success':
                    messageBox.classList.add('bg-green-600', 'text-white');
                    break;
                case 'error':
                    messageBox.classList.add('bg-red-600', 'text-white');
                    break;
                case 'info':
                default:
                    messageBox.classList.add('bg-purple-500', 'text-white');
                    break;
            }

            messageBox.classList.remove('hidden');
            
            // Hide the message after a few seconds
            setTimeout(() => {
                messageBox.classList.add('hidden');
            }, 5000);
        }

        /**
         * Reusable function to toggle password visibility.
         * @param {HTMLInputElement} passwordInput The input element.
         * @param {HTMLElement} toggleButton The button/icon element.
         */
        function setupPasswordToggle(passwordInput, toggleButton) {
            toggleButton.addEventListener('click', () => {
                const icon = toggleButton.querySelector('i');
                if (passwordInput.type === 'password') {
                    passwordInput.type = 'text';
                    icon.classList.remove('fa-eye');
                    icon.classList.add('fa-eye-slash');
                } else {
                    passwordInput.type = 'password';
                    icon.classList.remove('fa-eye-slash');
                    icon.classList.add('fa-eye');
                }
            });
        }

        // Setup toggle functionality for each password field
        setupPasswordToggle(
            document.getElementById('password'),
            document.getElementById('togglePassword')
        );
        setupPasswordToggle(
            document.getElementById('signupPassword'),
            document.getElementById('toggleSignupPassword')
        );
        setupPasswordToggle(
            document.getElementById('confirmPassword'),
            document.getElementById('toggleConfirmPassword')
        );

        /**
         * Client-side password confirmation validation for the signup form.
         * Now uses the custom message box instead of alert().
         */
        document.getElementById('signupForm').addEventListener('submit', function(e) {
            const password = document.getElementById('signupPassword').value;
            const confirmPassword = document.getElementById('confirmPassword').value;
            
            if (password !== confirmPassword) {
                e.preventDefault();
                showMessage('Passwords do not match!', 'error');
                return false;
            }
            
            if (password.length < 6) {
                e.preventDefault();
                showMessage('Password must be at least 6 characters long!', 'error');
                return false;
            }
        });
    </script>
</body>
</html>

"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Dashboard</title>
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for user icon -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        body {
            font-family: 'Inter', sans-serif;
            transition: background-color 0.3s ease, color 0.3s ease; /* Smooth transition for theme changes */
        }
        /* Custom scrollbar for content area */
        .custom-scrollbar::-webkit-scrollbar {
            width: 8px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
            background: #e2e8f0;
            border-radius: 10px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
            background: #94a3b8;
            border-radius: 10px;
        }
        .dark .custom-scrollbar::-webkit-scrollbar-track {
            background: #1e293b;
        }
        .dark .custom-scrollbar::-webkit-scrollbar-thumb {
            background: #475569;
        }
        
        /* Custom background gradients for light and dark modes */
        body.light-theme {
            background: linear-gradient(to right, #FF6B6B, #FFD93D); /* Pink to Yellowish-Orange */
        }
        body.dark-theme {
            background: linear-gradient(to right, #3F0071, #6A00B8); /* Deep Purple to Violet */
        }

        /* Theme specific colors adjusted for the new gradients */
        .dark .bg-white { background-color: #2d3748; } /* Darker background for elements in dark mode */
        .dark .text-gray-900 { color: #e2e8f0; } /* Lighter text for dark mode */
        .dark .text-gray-700 { color: #a0aec0; } /* Lighter gray text for dark mode */
        .dark .border-gray-200 { border-color: #2d3748; } /* Darker borders for dark mode */
        .dark .bg-gray-100 { background-color: #1a202c; } /* Darker light gray for dark mode */
        .dark .hover\:bg-gray-200:hover { background-color: #2d3748; } /* Darker hover for dark mode */
        .dark .text-gray-400 { color: #718096; } /* Adjusted gray text for dark mode */
        .dark .text-purple-600 { color: #9f7aea; } /* Adjusted purple for dark mode */
        .dark .bg-purple-100 { background-color: rgba(159, 122, 234, 0.2); } /* Active link background in dark mode */
        .dark .bg-gray-50 { background-color: #1a202c; } /* Background for cards in dark mode */
        .dark .bg-gray-900 { background-color: #1a202c; } /* Background for cards in dark mode */


        .fade-in { animation: fadeIn 0.5s ease-in-out; }
        @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
        
        /* Theme toggle button styling from login screen */
        .theme-toggle-btn {
            padding: 0.75rem; /* p-3 */
            border-radius: 9999px; /* rounded-full */
            background-color: rgba(255, 255, 255, 0.2); /* bg-white/20 */
            backdrop-filter: blur(8px); /* backdrop-blur-sm */
            border: 1px solid rgba(255, 255, 255, 0.3); /* border border-white/30 */
            transition: all 0.3s ease;
            box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05); /* shadow-lg */
            cursor: pointer;
        }
        .theme-toggle-btn:hover {
            background-color: rgba(255, 255, 255, 0.3); /* hover:bg-white/30 */
            transform: scale(1.05); /* subtle hover effect */
        }
        .theme-toggle-btn svg {
            width: 1.5rem; /* w-6 */
            height: 1.5rem; /* h-6 */
        }
    </style>
</head>
<body class="light-theme text-gray-900 transition-colors duration-300">

    <div class="flex h-screen overflow-hidden">
        <!-- Sidebar -->
        <aside id="sidebar" class="bg-white dark:bg-gray-800 w-64 p-6 flex flex-col justify-between shadow-xl transform -translate-x-full md:translate-x-0 transition-transform duration-300 ease-in-out z-50 fixed md:static">
            <div>
                <!-- Sidebar Header: Logo and EduAdvisor text -->
                <div class="h-16 flex items-center p-4 space-x-2">
                    <img src="static/images/logo.png" alt="EduAdvisor Logo" class="h-10 w-10 rounded-lg">
                    <span class="text-2xl font-bold text-gray-900 dark:text-white">EduAdvisor</span>
                </div>

                <!-- Navigation Links -->
                <nav class="space-y-2">
                    <a href="#" class="nav-link flex items-center p-3 rounded-xl hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200" data-page="dashboard">
                        <i class="fas fa-home w-5 mr-3"></i>
                        Dashboard
                    </a>
                    <a href="{{ url_for('academic_profile') }}" class="nav-link flex items-center p-3 rounded-xl hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200" data-page="academic-profile">
    <i class="fas fa-user-graduate w-5 mr-3"></i>
    Academic Profile
</a>
                    <a href="#" class="nav-link flex items-center p-3 rounded-xl hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200" data-page="career-exploration">
                        <i class="fas fa-search-dollar w-5 mr-3"></i>
                        Career Exploration
                    </a>
                    <a href="#" class="nav-link flex items-center p-3 rounded-xl hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200" data-page="skill-assessment">
                        <i class="fas fa-tasks w-5 mr-3"></i>
                        Skill Assessment
                    </a>
                    <a href="#" class="nav-link flex items-center p-3 rounded-xl hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200" data-page="entrance-exams">
                        <i class="fas fa-pencil-alt w-5 mr-3"></i>
                        Entrance Exams
                    </a>
                    <a href="#" class="nav-link flex items-center p-3 rounded-xl hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200" data-page="progress-tracking">
                        <i class="fas fa-chart-line w-5 mr-3"></i>
                        Progress Tracking
                    </a>
                    <a href="#" class="nav-link flex items-center p-3 rounded-xl hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200" data-page="feedback">
                        <i class="fas fa-comments w-5 mr-3"></i>
                        Feedback
                    </a>
                </nav>
            </div>

            <!-- Footer Section of Sidebar -->
            <div class="mt-auto">
                <a href="/logout" class="flex items-center p-3 rounded-xl text-red-500 hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200 mt-2">
                    <i class="fas fa-sign-out-alt w-5 mr-3"></i>
                    Logout
                </a>
                <!-- Theme toggle button at the bottom of the sidebar -->
                <div class="flex items-center justify-between mt-4">
                    <span class="text-sm">Theme</span>
                    <button id="theme-toggle" class="theme-toggle-btn">
                        <svg id="sun-icon" class="h-5 w-5 text-yellow-400" fill="currentColor" viewBox="0 0 20 20">
                            <path fill-rule="evenodd" d="M10 2a1 1 0 011 1v1a1 1 0 11-2 0V3a1 1 0 011-1zm4 8a4 4 0 11-8 0 4 4 0 018 0zm-.464 4.95l.707.707a1 1 0 001.414-1.414l-.707-.707a1 1 0 00-1.414 1.414zm2.12-10.607a1 1 0 010 1.414l-.706.707a1 1 0 11-1.414-1.414l.707-.707a1 1 0 011.414 0zM17 11a1 1 0 100-2h-1a1 1 0 100 2h1zm-7 4a1 1 0 011 1v1a1 1 0 11-2 0v-1a1 1 0 011-1zM5.05 6.464A1 1 0 106.465 5.05l-.708-.707a1 1 0 00-1.414 1.414l.707.707zm1.414 8.486l-.707.707a1 1 0 01-1.414-1.414l.707-.707a1 1 0 011.414 1.414zM4 11a1 1 0 100-2H3a1 1 0 000 2h1z" clip-rule="evenodd"></path>
                        </svg>
                        <svg id="moon-icon" class="h-5 w-5 text-gray-300 hidden" fill="currentColor" viewBox="0 0 20 20">
                            <path d="M17.293 13.293A8 8 0 016.707 2.707a8.001 8.001 0 1010.586 10.586z"></path>
                        </svg>
                    </button>
                </div>
            </div>
        </aside>

        <!-- Main Content Area -->
        <div class="flex-1 flex flex-col overflow-hidden">
            <!-- Header for Mobile -->
            <header class="bg-white dark:bg-gray-800 shadow-sm md:hidden p-4 flex items-center justify-between">
                <button id="menu-button" class="text-gray-800 dark:text-white focus:outline-none">
                    <svg class="h-6 w-6" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M3 5a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zM3 10a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zM3 15a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z" clip-rule="evenodd" /></svg>
                </button>
                <h1 class="text-xl font-bold text-gray-800 dark:text-white">Dashboard</h1>
                <div class="w-6 h-6"></div>
            </header>

            <!-- Main container for dynamic content -->
            <main class="flex-1 overflow-x-hidden overflow-y-auto p-8 custom-scrollbar">
                <div id="main-content-container" class="space-y-8">
                    <!-- Dashboard Content -->
                </div>
            </main>
        </div>
    </div>

    <!-- JavaScript for dynamic content, theme switching, and profile picture upload -->
    <script>
        document.addEventListener('DOMContentLoaded', function() {
            const sidebar = document.getElementById('sidebar');
            const menuButton = document.getElementById('menu-button');
            const navLinks = document.querySelectorAll('.nav-link');
            const mainContentContainer = document.getElementById('main-content-container');
            const themeToggleBtn = document.getElementById('theme-toggle');
            const htmlTag = document.documentElement;
            const bodyTag = document.body; // Reference to the body element

            // --- Sidebar Toggle for Mobile ---
            menuButton.addEventListener('click', () => {
                sidebar.classList.toggle('-translate-x-full');
            });

            // Close sidebar when a nav link is clicked on mobile
            navLinks.forEach(link => {
                link.addEventListener('click', () => {
                    if (window.innerWidth < 768) {
                        sidebar.classList.add('-translate-x-full');
                    }
                });
            });

            // --- Theme Switching Logic ---
            const sunIcon = document.getElementById('sun-icon');
            const moonIcon = document.getElementById('moon-icon');

            // Set initial theme based on localStorage or default to light
            const currentTheme = localStorage.getItem('theme') || 'light';
            if (currentTheme === 'dark') {
                htmlTag.classList.add('dark');
                bodyTag.classList.remove('light-theme');
                bodyTag.classList.add('dark-theme');
                sunIcon.classList.add('hidden');
                moonIcon.classList.remove('hidden');
            } else {
                htmlTag.classList.add('light');
                bodyTag.classList.remove('dark-theme');
                bodyTag.classList.add('light-theme');
                sunIcon.classList.remove('hidden');
                moonIcon.classList.add('hidden');
            }

            themeToggleBtn.addEventListener('click', () => {
                if (htmlTag.classList.contains('dark')) {
                    htmlTag.classList.remove('dark');
                    htmlTag.classList.add('light');
                    bodyTag.classList.remove('dark-theme');
                    bodyTag.classList.add('light-theme');
                    localStorage.setItem('theme', 'light');
                    sunIcon.classList.remove('hidden');
                    moonIcon.classList.add('hidden');
                } else {
                    htmlTag.classList.remove('light');
                    htmlTag.classList.add('dark');
                    bodyTag.classList.remove('light-theme');
                    bodyTag.classList.add('dark-theme');
                    localStorage.setItem('theme', 'dark');
                    sunIcon.classList.add('hidden');
                    moonIcon.classList.remove('hidden');
                }
            });

            // --- Profile Picture Logic (remains unchanged) ---
            const profilePicturePlaceholder = `
                <div class="h-16 w-16 bg-gray-200 dark:bg-gray-700 rounded-full flex items-center justify-center">
                    <i class="fas fa-user-circle text-gray-400 dark:text-gray-500 text-4xl"></i>
                </div>
            `;
            
            // Function to load the profile picture from localStorage
            function loadProfilePicture() {
                const savedImage = localStorage.getItem('profilePicture');
                if (savedImage) {
                    return `<img src="${savedImage}" alt="User Profile" class="h-16 w-16 rounded-full object-cover border-2 border-purple-500 shadow-md">`;
                }
                return profilePicturePlaceholder;
            }

            // Function to handle image upload
            function setupImageUpload(container) {
                const profileImgContainer = container.querySelector('#profile-img-container');
                const fileInput = container.querySelector('#profile-upload');
                const profileUploadArea = container.querySelector('.group.relative.cursor-pointer'); 

                // Load initial image on setup
                profileImgContainer.innerHTML = loadProfilePicture();
                
                // Add event listener for the file input change
                fileInput.addEventListener('change', function(e) {
                    const file = e.target.files[0];
                    if (file) {
                        // Display a loading state
                        profileImgContainer.innerHTML = `<div class="h-16 w-16 rounded-full flex items-center justify-center bg-gray-200 dark:bg-gray-700 text-gray-500">Uploading...</div>`;
                        
                        const reader = new FileReader();
                        reader.onload = function(event) {
                            const imageUrl = event.target.result;
                            // Save the image to local storage
                            localStorage.setItem('profilePicture', imageUrl);
                            // Update the image element
                            profileImgContainer.innerHTML = `<img src="${imageUrl}" alt="User Profile" class="h-16 w-16 rounded-full object-cover border-2 border-purple-500 shadow-md">`;
                        };
                        reader.readAsDataURL(file);
                    }
                });

                // Add a click listener to the profile upload area to trigger the hidden file input
                if (profileUploadArea && fileInput) {
                    profileUploadArea.addEventListener('click', () => {
                        fileInput.click();
                    });
                }
            }

            // --- Content Switching Logic (remains unchanged) ---
            const content = {
                'dashboard': `
                    <div class="bg-white dark:bg-gray-800 p-8 rounded-2xl shadow-lg border border-gray-200 dark:border-gray-700">
                        <div class="flex items-center space-x-4 mb-6">
                            <!-- Profile Picture Upload Area -->
                            <div class="relative group cursor-pointer">
                                <div id="profile-img-container" class="h-16 w-16">
                                    <!-- Profile picture will be loaded here by JavaScript -->
                                </div>
                                <div class="absolute inset-0 bg-black bg-opacity-50 flex items-center justify-center rounded-full opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                                    <i class="fas fa-camera text-white text-xl"></i>
                                </div>
                                <input type="file" id="profile-upload" accept="image/*" class="hidden">
                            </div>
                            <div>
                                <h1 class="text-3xl font-extrabold text-purple-600 dark:text-purple-400">Hello, {{ user_name }}!</h1>
                                <p class="text-gray-500 dark:text-gray-400">Ready to explore your future?</p>
                            </div>
                        </div>
                        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                            <!-- Quick Stats -->
                            <div class="bg-gray-50 dark:bg-gray-900 p-6 rounded-xl border border-gray-100 dark:border-gray-700 shadow-md">
                                <h2 class="text-xl font-semibold mb-2 flex items-center">
                                    <svg class="w-5 h-5 mr-2 text-purple-500" fill="currentColor" viewBox="0 0 20 20"><path d="M10 2a8 8 0 100 16 8 8 0 000-16zM8.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4a1 1 0 00-1.414-1.414L10 10.586l-1.293-1.293z" /></svg>
                                    Quick Stats
                                </h2>
                                <p class="text-sm text-gray-500 dark:text-gray-400">A snapshot of your progress.</p>
                                <div class="mt-4 space-y-3">
                                    <div class="flex items-center justify-between">
                                        <span class="text-sm font-medium">Profile Completion</span>
                                        <span class="text-sm font-semibold text-green-500">85%</span>
                                    </div>
                                    <div class="w-full bg-gray-200 rounded-full h-2 dark:bg-gray-700">
                                        <div class="bg-green-500 h-2 rounded-full" style="width: 85%"></div>
                                    </div>
                                </div>
                            </div>
                            
                            <!-- Upcoming Deadlines -->
                            <div class="bg-gray-50 dark:bg-gray-900 p-6 rounded-xl border border-gray-100 dark:border-gray-700 shadow-md">
                                <h2 class="text-xl font-semibold mb-2 flex items-center">
                                    <svg class="w-5 h-5 mr-2 text-red-500" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M6 2a1 1 0 00-1 1v1H4a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V6a2 2 0 00-2-2h-1V3a1 1 0 10-2 0v1H7V3a1 1 0 00-1-1zm0 5a1 1 0 000 2h8a1 1 0 100-2H6z" clip-rule="evenodd" /></svg>
                                    Upcoming Deadlines
                                </h2>
                                <p class="text-sm text-gray-500 dark:text-gray-400">Don't miss these important dates.</p>
                                <ul class="mt-4 space-y-2 text-sm text-gray-700 dark:text-gray-300">
                                    <li class="flex items-center">
                                        <i class="fas fa-calendar-alt text-red-400 mr-2"></i>
                                        <span class="font-semibold">JEE Main 2025:</span> Application closes on Aug 30, 2024.
                                    </li>
                                    <li class="flex items-center">
                                        <i class="fas fa-calendar-alt text-red-400 mr-2"></i>
                                        <span class="font-semibold">NEET 2025:</span> Application closes on Sep 15, 2024.
                                    </li>
                                </ul>
                            </div>

                            <!-- Recommendations -->
                            <div class="bg-gray-50 dark:bg-gray-900 p-6 rounded-xl border border-gray-100 dark:border-gray-700 shadow-md">
                                <h2 class="text-xl font-semibold mb-2 flex items-center">
                                    <svg class="w-5 h-5 mr-2 text-purple-500" fill="currentColor" viewBox="0 0 20 20"><path d="M9 2a1 1 0 00-1 1v2H5a1 1 0 00-1 1v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 00-1-1h-3V3a1 1 0 00-1-1zM9 4V3h4v1H9z" /></svg>
                                    Recommendations
                                </h2>
                                <p class="text-sm text-gray-500 dark:text-gray-400">Personalized advice for your journey.</p>
                                <div class="mt-4">
                                    <p class="text-sm">Based on your academic performance and interests, we recommend exploring careers in <span class="text-purple-600 dark:text-purple-400 font-semibold">Computer Science, Data Science, and Robotics.</span></p>
                                </div>
                            </div>

                            <!-- Recent Activity -->
                            <div class="bg-gray-50 dark:bg-gray-900 p-6 rounded-xl border border-gray-100 dark:border-gray-700 shadow-md col-span-1 md:col-span-2 lg:col-span-1">
                                <h2 class="text-xl font-semibold mb-2 flex items-center">
                                    <svg class="w-5 h-5 mr-2 text-blue-500" fill="currentColor" viewBox="0 0 20 20"><path d="M9 12a1 1 0 100-2 1 1 0 000 2z" /><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-13a1 1 0 10-2 0v5a1 1 0 00.293.707l2.293 2.293a1 1 0 001.414-1.414L11 11.586V5z" clip-rule="evenodd" /></svg>
                                    Recent Activity
                                </h2>
                                <p class="text-sm text-gray-500 dark:text-gray-400">Your latest actions in the app.</p>
                                <ul class="mt-4 space-y-2 text-sm text-gray-700 dark:text-gray-300">
                                    <li class="flex items-center">
                                        <i class="fas fa-check-circle text-green-500 mr-2"></i>
                                        Completed 'Analytical Skills Test' with a score of 85%.
                                    </li>
                                    <li class="flex items-center">
                                        <i class="fas fa-upload text-blue-500 mr-2"></i>
                                        Uploaded your 10th Grade Marksheet.
                                    </li>
                                    <li class="flex items-center">
                                        <i class="fas fa-star text-yellow-500 mr-2"></i>
                                        Explored the 'Software Engineer' career path.
                                    </li>
                                </ul>
                            </div>
                            
                            <!-- Personalized Insights -->
                            <div class="bg-gray-50 dark:bg-gray-900 p-6 rounded-xl border border-gray-100 dark:border-gray-700 shadow-md col-span-1 md:col-span-2">
                                <h2 class="text-xl font-semibold mb-2 flex items-center">
                                    <svg class="w-5 h-5 mr-2 text-yellow-500" fill="currentColor" viewBox="0 0 20 20"><path d="M10 12a2 2 0 100-4 2 2 0 000 4z" /><path fill-rule="evenodd" d="M.458 10C1.732 5.943 5.522 3 10 3s8.268 2.943 9.542 7c-1.274 4.057-5.064 7-9.542 7S1.732 14.057.458 10zM14 10a4 4 0 11-8 0 4 4 0 018 0z" clip-rule="evenodd" /></svg>
                                    Personalized Insights
                                </h2>
                                <p class="text-sm text-gray-500 dark:text-gray-400">Tips and actions tailored for you.</p>
                                <div class="mt-4 text-sm text-gray-700 dark:text-gray-300">
                                    <p class="font-medium">💡 Your Math scores are strong! Consider taking the "Advanced Mathematics" skill assessment to challenge yourself and unlock new career opportunities.</p>
                                </div>
                            </div>
                        </div>
                    </div>
                 `,
                'academic-profile': `
    <div class="card">
        <a href="/academic_profile">📑 Academic Profile</a>
    </div>
`,
                'career-exploration': `
                    <div class="card">
                        <a href="{{ url_for('career_exploration') }}">🌐 Career Exploration</a>
                    </div>
                `,

                'skill-assessment': `
    <div class="card">
        <a href="/skill_assessment">🛠 Skill Assessment</a>
    </div>
`,

                'entrance-exams': `
                    <div class="card">
                         <a href="{{ url_for('exams') }}">📝 Exams</a>
                    </div>
                `,
              'progress-tracking': `
    <div class="card">
        <a href="{{ url_for('progress_tracking') }}">📊 Progress Tracking</a>
    </div>
`,
'feedback': `
    <div class="card">
        <a href="{{ url_for('feedback') }}">💬 Feedback & Support</a>
    </div>
                `
            };

            // Function to render content
            function showContent(pageId) {
                mainContentContainer.innerHTML = content[pageId] || content['dashboard'];
                
                // If it's the dashboard, set up the profile picture functionality
                if (pageId === 'dashboard') {
                    const dashboardContent = mainContentContainer.querySelector('.bg-white');
                    if (dashboardContent) {
                        setupImageUpload(dashboardContent);
                    }
                }
                
                // Update active link styling
                navLinks.forEach(link => {
                    if (link.dataset.page === pageId) {
                        link.classList.add('bg-purple-100', 'dark:bg-purple-600/50', 'text-purple-600', 'dark:text-white', 'font-semibold');
                    } else {
                        link.classList.remove('bg-purple-100', 'dark:bg-purple-600/50', 'text-purple-600', 'dark:text-white', 'font-semibold');
                    }
                });
            }

            // Initial content load
            showContent('dashboard');

            // Add event listeners to navigation links
            navLinks.forEach(link => {
                link.addEventListener('click', (e) => {
                    e.preventDefault();
                    showContent(link.dataset.page);
                });
            });

            // Handle click on the profile picture area to trigger file input
            mainContentContainer.addEventListener('click', (e) => {
                const profileUploadArea = e.target.closest('.group.relative.cursor-pointer');
                if (profileUploadArea) {
                    const fileInput = profileUploadArea.querySelector('#profile-upload');
                    if (fileInput) {
                        fileInput.click();
                    }
                }
            });
        });
    </script>

</body>
</html>

"""

ACADEMIC_PROFILE_HTML = """ 
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Dynamic Academic Profile</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/tesseract.js/4.1.1/tesseract.min.js"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        body { font-family: 'Inter', sans-serif; }
        .upload-card {
            background: white;
            border-radius: 20px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
            transition: all 0.3s ease;
        }
        .upload-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.15);
        }
        .upload-btn {
            background: linear-gradient(135deg, #8b5cf6, #a855f7);
            transition: all 0.3s ease;
        }
        .upload-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(139, 92, 246, 0.4);
        }
        .spinner { 
            border: 4px solid rgba(0, 0, 0, 0.1); 
            width: 20px; 
            height: 20px; 
            border-radius: 50%; 
            border-left-color: #8b5cf6; 
            animation: spin 1s ease infinite; 
        }
        @keyframes spin { 
            0% { transform: rotate(0deg); } 
            100% { transform: rotate(360deg); } 
        }
        .fade-in {
            animation: fadeIn 0.5s ease-in;
        }
        @keyframes fadeIn {
            0% { opacity: 0; transform: translateY(20px); }
            100% { opacity: 1; transform: translateY(0); }
        }
        .api-selector {
            background: linear-gradient(135deg, #f59e0b, #f97316);
        }
    </style>
</head>
<body class="bg-gray-100 min-h-screen">

<div class="container mx-auto px-4 py-8">
    <!-- Header Section -->
    <div class="text-center mb-12">
        <h1 class="text-4xl font-bold text-gray-800 mb-4">
            <i class="fas fa-user-graduate text-purple-600 mr-3"></i>
            Dynamic Academic Profile Analyzer
        </h1>
        <p class="text-gray-600 text-lg">Upload your marksheets to get AI-powered, personalized career insights.</p>
    </div>

    <!-- API Configuration Section -->
    <div class="max-w-4xl mx-auto mb-8">
        <div class="upload-card p-6">
            <h3 class="text-xl font-bold text-gray-800 mb-4">
                <i class="fas fa-cog text-orange-500 mr-2"></i>
                AI Configuration
            </h3>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-2">Select AI Service:</label>
                    <select id="ai-service" class="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500">
                        <option value="gemini" selected>Google Gemini (Configured ✓)</option>
                        <option value="groq">Groq (Fast & Free)</option>
                        <option value="openai">OpenAI GPT</option>
                        <option value="anthropic">Anthropic Claude</option>
                        <option value="local">Local Analysis</option>
                    </select>
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-2">API Key Status:</label>
                    <input type="password" id="api-key" placeholder="Gemini API key configured" 
                           class="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 bg-green-50" 
                           value="AIzaSyB-D6N1kq44HlnKA3z0iX-3zBvKKcahSvg" readonly>
                </div>
            </div>
        </div>
    </div>

    <!-- Upload Cards Section -->
    <div class="max-w-6xl mx-auto">
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
            <!-- 10th Grade Card -->
            <div class="upload-card p-8 text-center">
                <div class="mb-6">
                    <i class="fas fa-file-upload text-purple-600 text-5xl mb-4"></i>
                    <h2 class="text-2xl font-bold text-gray-800 mb-2">10th Grade Marksheet</h2>
                    <p class="text-gray-600">Upload a clear image of your marksheet.</p>
                </div>
                
                <div class="mb-4">
                    <label for="marksheet-10" class="cursor-pointer upload-btn text-white font-semibold py-3 px-8 rounded-full inline-block">
                        Choose File
                    </label>
                    <input type="file" id="marksheet-10" class="hidden" accept="image/*" data-grade="10">
                </div>
                
                <div id="status-10" class="text-sm text-gray-500 min-h-6"></div>
            </div>

            <!-- 12th Grade Card -->
            <div class="upload-card p-8 text-center">
                <div class="mb-6">
                    <i class="fas fa-file-upload text-purple-600 text-5xl mb-4"></i>
                    <h2 class="text-2xl font-bold text-gray-800 mb-2">12th Grade Marksheet</h2>
                    <p class="text-gray-600">Upload a clear image of your marksheet.</p>
                </div>
                
                <div class="mb-4">
                    <label for="marksheet-12" class="cursor-pointer upload-btn text-white font-semibold py-3 px-8 rounded-full inline-block">
                        Choose File
                    </label>
                    <input type="file" id="marksheet-12" class="hidden" accept="image/*" data-grade="12">
                </div>
                
                <div id="status-12" class="text-sm text-gray-500 min-h-6"></div>
            </div>
        </div>

        <!-- Results Section -->
        <div id="ai-results" class="hidden upload-card p-8 fade-in">
            <div class="text-center mb-6">
                <h3 class="text-2xl font-bold text-gray-800 mb-2">
                    <i class="fas fa-brain text-yellow-500 mr-2"></i>
                    AI Analysis Results
                </h3>
                <div class="spinner mx-auto hidden" id="loading-spinner"></div>
                <div id="analysis-status" class="text-sm text-gray-600 mt-2"></div>
            </div>
            
            <!-- Extracted Marks -->
            <div class="mb-8">
                <h4 class="text-xl font-semibold text-gray-700 mb-4">Extracted Academic Data:</h4>
                <div id="extracted-marks" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"></div>
            </div>
            
            <!-- Career Suggestions -->
            <div id="ai-suggestions">
                <h4 class="text-xl font-semibold text-gray-700 mb-4">
                    <i class="fas fa-lightbulb text-yellow-500 mr-2"></i>
                    AI-Powered Career Recommendations:
                </h4>
                <div id="suggestion-content" class="space-y-4"></div>
            </div>
        </div>
    </div>

    <!-- API Information Modal -->
    <div id="api-info-modal" class="hidden fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
        <div class="bg-white p-8 rounded-lg max-w-2xl mx-4">
            <h3 class="text-xl font-bold mb-4">AI Service Information</h3>
            <div id="api-info-content"></div>
            <button onclick="closeApiModal()" class="mt-4 bg-purple-600 text-white px-4 py-2 rounded-lg">Close</button>
        </div>
    </div>
</div>

<script>
// Global variables
let extractedData = {};
let currentGrade = null;

// API Configurations
const API_CONFIGS = {
    groq: {
        name: "Groq",
        endpoint: "https://api.groq.com/openai/v1/chat/completions",
        model: "mixtral-8x7b-32768",
        free: true,
        description: "Fast, free API with good performance"
    },
    openai: {
        name: "OpenAI",
        endpoint: "https://api.openai.com/v1/chat/completions",
        model: "gpt-3.5-turbo",
        free: false,
        description: "Most popular AI service, requires paid API key"
    },
    anthropic: {
        name: "Anthropic Claude",
        endpoint: "https://api.anthropic.com/v1/messages",
        model: "claude-3-haiku-20240307",
        free: false,
        description: "High-quality responses, excellent for analysis"
    },
    gemini: {
        name: "Google Gemini",
        endpoint: "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent",
        model: "gemini-pro",
        free: true,
        description: "Google's AI with free tier available"
    },
    local: {
        name: "Local Analysis",
        endpoint: null,
        model: "rule-based",
        free: true,
        description: "Advanced rule-based analysis without API calls"
    }
};

// Enhanced OCR text processing
function extractMarksFromText(text, grade) {
    const extractedMarks = {};
    const lines = text.split('\n').map(line => line.trim()).filter(line => line.length > 0);
    
    // Enhanced subject patterns with more variations
    const subjectPatterns = {
        '10': [
            { name: 'Mathematics', patterns: ['math', 'mathematics', 'maths', 'गणित'] },
            { name: 'Science', patterns: ['science', 'physics', 'chemistry', 'biology', 'विज्ञान'] },
            { name: 'English', patterns: ['english', 'lang', 'language', 'अंग्रेजी'] },
            { name: 'Social Science', patterns: ['social', 'history', 'geography', 'civics', 'सामाजिक'] },
            { name: 'Hindi', patterns: ['hindi', 'हिंदी', 'हिन्दी'] }
        ],
        '12': [
            { name: 'Mathematics', patterns: ['math', 'mathematics', 'maths', 'गणित'] },
            { name: 'Physics', patterns: ['physics', 'भौतिकी'] },
            { name: 'Chemistry', patterns: ['chemistry', 'रसायन'] },
            { name: 'Biology', patterns: ['biology', 'जीव'] },
            { name: 'English', patterns: ['english', 'अंग्रेजी'] },
            { name: 'Computer Science', patterns: ['computer', 'cs', 'informatics', 'कंप्यूटर'] }
        ]
    };

    const subjects = subjectPatterns[grade] || subjectPatterns['10'];
    
    // Multiple extraction patterns
    for (const line of lines) {
        const lowerLine = line.toLowerCase();
        
        // Pattern 1: Subject followed by marks
        for (const subject of subjects) {
            for (const pattern of subject.patterns) {
                if (lowerLine.includes(pattern)) {
                    // Look for marks in various formats
                    const markPatterns = [
                        /\b([6-9][0-9]|100)\b/g,
                        /(\d{2,3})\s*(?:marks?|%|\/100)/gi,
                        /(?:obtained|scored|got)\s*(\d{2,3})/gi
                    ];
                    
                    for (const regex of markPatterns) {
                        const matches = [...line.matchAll(regex)];
                        if (matches.length > 0) {
                            const marks = matches.map(m => parseInt(m[1])).filter(m => m >= 35 && m <= 100);
                            if (marks.length > 0) {
                                extractedMarks[subject.name] = Math.max(...marks);
                                break;
                            }
                        }
                    }
                }
            }
        }
    }

    // If no marks found, use enhanced text analysis
    if (Object.keys(extractedMarks).length === 0) {
        const allNumbers = text.match(/\b([4-9][0-9]|100)\b/g);
        if (allNumbers) {
            const validMarks = allNumbers.map(n => parseInt(n)).filter(n => n >= 40 && n <= 100);
            if (validMarks.length >= 3) {
                const subjectList = subjects.slice(0, Math.min(validMarks.length, 5));
                subjectList.forEach((subject, index) => {
                    if (validMarks[index]) {
                        extractedMarks[subject.name] = validMarks[index];
                    }
                });
            }
        }
    }

    return extractedMarks;
}

// Advanced AI-based career analysis
async function getAICareerSuggestions(academicData, grade, aiService = 'local') {
    const analysisStatus = document.getElementById('analysis-status');
    
    if (aiService === 'local') {
        return getLocalCareerSuggestions(academicData, grade);
    }

    const apiKey = document.getElementById('api-key').value;
    const config = API_CONFIGS[aiService];
    
    if (!apiKey && !config.free) {
        throw new Error(`API key required for ${config.name}`);
    }

    analysisStatus.textContent = `Analyzing with ${config.name}...`;

    const prompt = `As a career counselor, analyze this academic data for a grade ${grade} student:

Academic Performance:
${Object.entries(academicData).map(([subject, marks]) => `${subject}: ${marks}`).join('\n')}

Please provide:
1. Strengths and weaknesses analysis
2. Top 5 career field recommendations with confidence levels
3. Specific career options within each field
4. Next academic steps or entrance exams to focus on
5. Skills to develop

Format the response as JSON with this structure:
{
  "analysis": "overall analysis",
  "strengths": ["strength1", "strength2"],
  "recommendations": [
    {
      "field": "field name",
      "confidence": "High/Medium/Low",
      "reason": "explanation",
      "careers": ["career1", "career2"],
      "nextSteps": ["step1", "step2"]
    }
  ]
}`;

    try {
        let response;
        
        switch (aiService) {
            case 'groq':
                response = await callGroqAPI(prompt, apiKey);
                break;
            case 'openai':
                response = await callOpenAIAPI(prompt, apiKey);
                break;
            case 'gemini':
                response = await callGeminiAPI(prompt, apiKey);
                break;
            case 'anthropic':
                response = await callAnthropicAPI(prompt, apiKey);
                break;
            default:
                throw new Error('Unsupported AI service');
        }

        analysisStatus.textContent = `Analysis complete with ${config.name}`;
        return JSON.parse(response);
        
    } catch (error) {
        console.error('AI API Error:', error);
        analysisStatus.textContent = `Failed to get AI analysis. Using local analysis...`;
        return getLocalCareerSuggestions(academicData, grade);
    }
}

// API calling functions
async function callGroqAPI(prompt, apiKey) {
    const response = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${apiKey || 'gsk_demo_key'}`
        },
        body: JSON.stringify({
            model: 'mixtral-8x7b-32768',
            messages: [{ role: 'user', content: prompt }],
            temperature: 0.3
        })
    });
    
    const data = await response.json();
    return data.choices[0].message.content;
}

async function callOpenAIAPI(prompt, apiKey) {
    const response = await fetch('https://api.openai.com/v1/chat/completions', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${apiKey}`
        },
        body: JSON.stringify({
            model: 'gpt-3.5-turbo',
            messages: [{ role: 'user', content: prompt }],
            temperature: 0.3
        })
    });
    
    const data = await response.json();
    return data.choices[0].message.content;
}

async function callGeminiAPI(prompt, apiKey) {
    const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key=${apiKey}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            contents: [{ 
                parts: [{ 
                    text: prompt + "\n\nPlease provide a detailed JSON response with analysis and specific recommendations." 
                }] 
            }],
            generationConfig: {
                temperature: 0.3,
                topK: 40,
                topP: 0.95,
                maxOutputTokens: 2048,
            }
        })
    });
    
    if (!response.ok) {
        throw new Error(`Gemini API error: ${response.status} ${response.statusText}`);
    }
    
    const data = await response.json();
    
    if (!data.candidates || !data.candidates[0] || !data.candidates[0].content) {
        throw new Error('Invalid response from Gemini API');
    }
    
    return data.candidates[0].content.parts[0].text;
}

async function callAnthropicAPI(prompt, apiKey) {
    const response = await fetch('https://api.anthropic.com/v1/messages', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'x-api-key': apiKey,
            'anthropic-version': '2023-06-01'
        },
        body: JSON.stringify({
            model: 'claude-3-haiku-20240307',
            max_tokens: 1000,
            messages: [{ role: 'user', content: prompt }]
        })
    });
    
    const data = await response.json();
    return data.content[0].text;
}

// Enhanced local career suggestions
function getLocalCareerSuggestions(marks, grade) {
    const subjects = Object.keys(marks);
    const avgMark = subjects.reduce((sum, subject) => sum + (parseInt(marks[subject]) || 0), 0) / subjects.length;
    
    let recommendations = [];
    
    const mathMark = parseInt(marks['Mathematics'] || 0);
    const scienceMark = Math.max(parseInt(marks['Science'] || 0), parseInt(marks['Physics'] || 0), parseInt(marks['Chemistry'] || 0), parseInt(marks['Biology'] || 0));
    const englishMark = parseInt(marks['English'] || 0);
    const biologMark = parseInt(marks['Biology'] || 0);
    const physicsMark = parseInt(marks['Physics'] || 0);
    const chemistryMark = parseInt(marks['Chemistry'] || 0);
    
    // Engineering & Technology
    if (mathMark >= 80 && (scienceMark >= 75 || physicsMark >= 75)) {
        recommendations.push({
            field: "Engineering & Technology",
            confidence: mathMark >= 90 ? "High" : "Medium",
            reason: `Strong mathematical aptitude (${mathMark}) and science foundation (${scienceMark || physicsMark})`,
            careers: ["Computer Science Engineering", "Mechanical Engineering", "Electrical Engineering", "Electronics", "Data Science", "AI/ML Engineering"],
            nextSteps: ["JEE Main/Advanced preparation", "Programming language courses", "Mathematics enhancement"]
        });
    }
    
    // Medical & Healthcare
    if (biologMark >= 80 || (scienceMark >= 85 && grade === '12')) {
        recommendations.push({
            field: "Medical & Healthcare",
            confidence: biologMark >= 90 ? "High" : "Medium",
            reason: `Excellent biological sciences performance (${biologMark || scienceMark})`,
            careers: ["Medicine (MBBS)", "Dentistry", "Pharmacy", "Nursing", "Biotechnology", "Medical Research"],
            nextSteps: ["NEET preparation", "Biology advanced study", "Medical entrance coaching"]
        });
    }
    
    // Pure Sciences & Research
    if ((physicsMark >= 85 || chemistryMark >= 85) && mathMark >= 75) {
        recommendations.push({
            field: "Pure Sciences & Research",
            confidence: "Medium",
            reason: `Strong foundation in core sciences (Physics: ${physicsMark}, Chemistry: ${chemistryMark})`,
            careers: ["Research Scientist", "Chemistry", "Physics", "Academia", "R&D Specialist"],
            nextSteps: ["Bachelor's in Science", "Research methodology courses", "Laboratory skills development"]
        });
    }
    
    // Business & Commerce
    if (avgMark >= 75 && englishMark >= 70) {
        recommendations.push({
            field: "Business & Management",
            confidence: avgMark >= 85 ? "High" : "Medium",
            reason: `Good overall performance (${Math.round(avgMark)}%) and communication skills`,
            careers: ["Business Administration", "Commerce", "Finance", "Marketing", "Entrepreneurship", "CA/CS"],
            nextSteps: ["Commerce stream selection", "Business communication skills", "Financial literacy courses"]
        });
    }
    
    // Arts & Humanities
    if (englishMark >= 80 || (avgMark >= 70 && englishMark >= 70)) {
        recommendations.push({
            field: "Arts & Social Sciences",
            confidence: englishMark >= 85 ? "High" : "Medium",
            reason: `Strong language and communication abilities (${englishMark})`,
            careers: ["Literature", "Journalism", "Psychology", "Law", "Education", "Social Work", "Content Writing"],
            nextSteps: ["Arts stream with preferred subjects", "Writing skills development", "Public speaking practice"]
        });
    }
    
    // Creative & Design
    if (avgMark >= 65) {
        recommendations.push({
            field: "Creative Arts & Design",
            confidence: "Medium",
            reason: "Creative potential with solid academic foundation",
            careers: ["Graphic Design", "Fashion Design", "Architecture", "Fine Arts", "Media Production", "UI/UX Design"],
            nextSteps: ["Portfolio development", "Design software learning", "Creative workshops"]
        });
    }
    
    return {
        analysis: `Based on your grade ${grade} performance with an average of ${Math.round(avgMark)}%, you show particular strength in ${getTopSubjects(marks).join(', ')}.`,
        strengths: getStrengths(marks),
        recommendations: recommendations.slice(0, 5) // Top 5 recommendations
    };
}

function getTopSubjects(marks) {
    return Object.entries(marks)
        .sort(([,a], [,b]) => parseInt(b) - parseInt(a))
        .slice(0, 2)
        .map(([subject]) => subject);
}

function getStrengths(marks) {
    const strengths = [];
    Object.entries(marks).forEach(([subject, mark]) => {
        const numMark = parseInt(mark);
        if (numMark >= 85) strengths.push(`Excellent in ${subject}`);
        else if (numMark >= 75) strengths.push(`Strong in ${subject}`);
    });
    return strengths.length > 0 ? strengths : ["Consistent academic performance"];
}

// Main processing function
async function processMarksheet(file, statusElement, grade) {
    statusElement.innerHTML = `<div class="flex items-center justify-center text-blue-600">
        <div class="spinner mr-2"></div>Processing image...
    </div>`;

    try {
        // OCR Processing
        const { data: { text } } = await Tesseract.recognize(file, 'eng+hin', {
            logger: m => {
                if (m.status === 'recognizing text') {
                    const progress = Math.round(m.progress * 100);
                    statusElement.innerHTML = `<div class="flex items-center justify-center text-blue-600">
                        <div class="spinner mr-2"></div>Extracting text... ${progress}%
                    </div>`;
                }
            }
        });

        statusElement.innerHTML = `<div class="flex items-center justify-center text-green-600">
            <i class="fas fa-check-circle mr-2"></i>Text extraction complete!
        </div>`;

        // Extract academic data
        const extractedMarks = extractMarksFromText(text, grade);
        extractedData = { ...extractedData, ...extractedMarks };
        currentGrade = grade;

        await displayResults(extractedMarks, grade);
        
    } catch (error) {
        console.error('Processing Error:', error);
        statusElement.innerHTML = `<div class="flex items-center justify-center text-red-600">
            <i class="fas fa-exclamation-triangle mr-2"></i>Processing failed. Please try again.
        </div>`;
    }
}

async function displayResults(marks, grade) {
    const loadingSpinner = document.getElementById('loading-spinner');
    const aiResults = document.getElementById('ai-results');
    const extractedMarksDiv = document.getElementById('extracted-marks');
    const suggestionContent = document.getElementById('suggestion-content');
    
    loadingSpinner.classList.remove('hidden');
    aiResults.classList.remove('hidden');
    extractedMarksDiv.innerHTML = '';
    suggestionContent.innerHTML = '';

    // Display extracted marks
    Object.entries(marks).forEach(([subject, mark]) => {
        extractedMarksDiv.innerHTML += `
            <div class="bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
                <div class="text-center">
                    <p class="font-semibold text-gray-700 mb-1">${subject}</p>
                    <p class="text-2xl font-bold text-purple-600">${mark}</p>
                </div>
            </div>
        `;
    });

    // Get AI-powered career suggestions
    try {
        const aiService = document.getElementById('ai-service').value;
        const careerData = await getAICareerSuggestions(marks, grade, aiService);
        
        // Display analysis
        if (careerData.analysis) {
            suggestionContent.innerHTML += `
                <div class="bg-blue-50 border-l-4 border-blue-400 p-4 mb-6">
                    <div class="flex">
                        <div class="flex-shrink-0">
                            <i class="fas fa-info-circle text-blue-400"></i>
                        </div>
                        <div class="ml-3">
                            <p class="text-sm text-blue-700">${careerData.analysis}</p>
                        </div>
                    </div>
                </div>
            `;
        }
        
        // Display recommendations
        careerData.recommendations.forEach((suggestion, index) => {
            const confidenceColor = suggestion.confidence === 'High' ? 'text-green-600' : 
                                   suggestion.confidence === 'Medium' ? 'text-yellow-600' : 'text-blue-600';
            
            suggestionContent.innerHTML += `
                <div class="bg-white p-6 rounded-lg border-2 hover:shadow-md transition-shadow duration-300">
                    <div class="flex items-start">
                        <div class="flex-shrink-0 mr-4">
                            <div class="w-10 h-10 rounded-full bg-purple-100 flex items-center justify-center">
                                <span class="text-purple-600 font-bold">${index + 1}</span>
                            </div>
                        </div>
                        <div class="flex-1">
                            <div class="flex items-center justify-between mb-2">
                                <h5 class="text-lg font-bold text-gray-800">${suggestion.field}</h5>
                                <span class="px-3 py-1 rounded-full text-xs font-semibold ${confidenceColor} bg-white border">
                                    ${suggestion.confidence} Match
                                </span>
                            </div>
                            <p class="text-gray-600 text-sm mb-3">${suggestion.reason}</p>
                            
                            <div class="mb-3">
                                <h6 class="font-semibold text-gray-700 mb-2">Career Options:</h6>
                                <div class="flex flex-wrap gap-2">
                                    ${suggestion.careers.map(career => 
                                        `<span class="px-3 py-1 bg-purple-100 text-purple-700 rounded-full text-xs font-medium">${career}</span>`
                                    ).join('')}
                                </div>
                            </div>
                            
                            ${suggestion.nextSteps ? `
                                <div>
                                    <h6 class="font-semibold text-gray-700 mb-2">Next Steps:</h6>
                                    <ul class="text-sm text-gray-600">
                                        ${suggestion.nextSteps.map(step => `<li class="mb-1">• ${step}</li>`).join('')}
                                    </ul>
                                </div>
                            ` : ''}
                        </div>
                    </div>
                </div>
            `;
        });
        
        loadingSpinner.classList.add('hidden');
    } catch (error) {
        console.error('Career suggestion error:', error);
        document.getElementById('analysis-status').textContent = 'Error generating suggestions. Please check your API configuration.';
        loadingSpinner.classList.add('hidden');
    }
}

// Event listeners
document.addEventListener('DOMContentLoaded', function() {
    const marksheet10 = document.getElementById('marksheet-10');
    const marksheet12 = document.getElementById('marksheet-12');
    const status10 = document.getElementById('status-10');
    const status12 = document.getElementById('status-12');
    const aiServiceSelect = document.getElementById('ai-service');
    const apiKeyInput = document.getElementById('api-key');

    // Setup file upload listeners
    function setupFileInputListener(fileInput, statusElement) {
        fileInput.addEventListener('change', async (e) => {
            const file = e.target.files[0];
            if (file) {
                const grade = fileInput.dataset.grade;
                await processMarksheet(file, statusElement, grade);
            }
        });
    }

    setupFileInputListener(marksheet10, status10);
    setupFileInputListener(marksheet12, status12);

    // AI service change handler
    aiServiceSelect.addEventListener('change', function() {
        const selectedService = this.value;
        const config = API_CONFIGS[selectedService];
        const apiKeyInput = document.getElementById('api-key');
        
        if (selectedService === 'gemini') {
            apiKeyInput.value = 'AIzaSyB-D6N1kq44HlnKA3z0iX-3zBvKKcahSvg';
            apiKeyInput.className = 'w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 bg-green-50';
            apiKeyInput.placeholder = 'Gemini API key configured ✓';
            apiKeyInput.readOnly = true;
        } else if (config.free) {
            apiKeyInput.value = '';
            apiKeyInput.className = 'w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500';
            apiKeyInput.placeholder = `API key optional for ${config.name}`;
            apiKeyInput.readOnly = false;
            apiKeyInput.required = false;
        } else {
            apiKeyInput.value = '';
            apiKeyInput.className = 'w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500';
            apiKeyInput.placeholder = `API key required for ${config.name}`;
            apiKeyInput.readOnly = false;
            apiKeyInput.required = true;
        }
        
        // Show service info
        showApiInfo(selectedService);
    });

    // Initialize with default service
    aiServiceSelect.dispatchEvent(new Event('change'));
});

function showApiInfo(service) {
    const config = API_CONFIGS[service];
    const infoContent = document.getElementById('api-info-content');
    
    let apiInstructions = '';
    
    switch(service) {
        case 'groq':
            apiInstructions = `
                <h4 class="font-semibold mb-2">Groq Setup:</h4>
                <p class="text-sm mb-2">1. Visit <a href="https://console.groq.com" target="_blank" class="text-blue-600 underline">console.groq.com</a></p>
                <p class="text-sm mb-2">2. Sign up for free account</p>
                <p class="text-sm mb-2">3. Generate API key from dashboard</p>
                <p class="text-sm text-green-600">✓ Free tier available with good limits</p>
            `;
            break;
        case 'openai':
            apiInstructions = `
                <h4 class="font-semibold mb-2">OpenAI Setup:</h4>
                <p class="text-sm mb-2">1. Visit <a href="https://platform.openai.com" target="_blank" class="text-blue-600 underline">platform.openai.com</a></p>
                <p class="text-sm mb-2">2. Create account and add billing information</p>
                <p class="text-sm mb-2">3. Generate API key from API keys section</p>
                <p class="text-sm text-yellow-600">⚠ Requires payment after free credits</p>
            `;
            break;
        case 'gemini':
            apiInstructions = `
                <h4 class="font-semibold mb-2 text-green-600">Google Gemini - Ready to Use! ✓</h4>
                <p class="text-sm mb-2 text-green-700">✓ API key is already configured and active</p>
                <p class="text-sm mb-2">✓ High-quality AI analysis enabled</p>
                <p class="text-sm mb-2">✓ Detailed career recommendations</p>
                <p class="text-sm mb-2">✓ Personalized insights based on your marks</p>
                <div class="bg-green-100 p-3 rounded-lg mt-3">
                    <p class="text-sm text-green-800"><strong>Ready to analyze!</strong> Just upload your marksheet and get instant AI-powered career guidance.</p>
                </div>
            `;
            break;
        case 'anthropic':
            apiInstructions = `
                <h4 class="font-semibold mb-2">Anthropic Claude Setup:</h4>
                <p class="text-sm mb-2">1. Visit <a href="https://console.anthropic.com" target="_blank" class="text-blue-600 underline">console.anthropic.com</a></p>
                <p class="text-sm mb-2">2. Create account and verify</p>
                <p class="text-sm mb-2">3. Generate API key from settings</p>
                <p class="text-sm text-yellow-600">⚠ Requires payment after free credits</p>
            `;
            break;
        case 'local':
            apiInstructions = `
                <h4 class="font-semibold mb-2">Local Analysis:</h4>
                <p class="text-sm mb-2">• Uses advanced rule-based algorithms</p>
                <p class="text-sm mb-2">• No API key required</p>
                <p class="text-sm mb-2">• Instant analysis</p>
                <p class="text-sm text-green-600">✓ Completely free and private</p>
            `;
            break;
    }
    
    infoContent.innerHTML = `
        <div class="mb-4">
            <h4 class="font-semibold text-lg mb-2">${config.name}</h4>
            <p class="text-gray-600 mb-4">${config.description}</p>
            ${apiInstructions}
        </div>
    `;
}

function closeApiModal() {
    document.getElementById('api-info-modal').classList.add('hidden');
}

// Utility functions for enhanced analysis
function analyzeSubjectStrengths(marks) {
    const analysis = {
        stem: 0,
        humanities: 0,
        commerce: 0,
        overall: 0
    };
    
    Object.entries(marks).forEach(([subject, mark]) => {
        const numMark = parseInt(mark);
        analysis.overall += numMark;
        
        if (['Mathematics', 'Physics', 'Chemistry', 'Biology', 'Science'].includes(subject)) {
            analysis.stem += numMark;
        } else if (['English', 'Hindi', 'Social Science', 'History', 'Geography'].includes(subject)) {
            analysis.humanities += numMark;
        }
    });
    
    const subjectCount = Object.keys(marks).length;
    analysis.overall = analysis.overall / subjectCount;
    
    return analysis;
}

function generateDetailedInsights(marks, grade) {
    const insights = [];
    const analysis = analyzeSubjectStrengths(marks);
    
    if (analysis.stem > analysis.humanities + 20) {
        insights.push("Strong STEM orientation detected - consider science/engineering streams");
    } else if (analysis.humanities > analysis.stem + 15) {
        insights.push("Strong humanities aptitude - consider arts/social science streams");
    }
    
    const topSubject = Object.entries(marks).reduce((a, b) => parseInt(marks[a[0]]) > parseInt(marks[b[0]]) ? a : b);
    insights.push(`Strongest subject: ${topSubject[0]} (${topSubject[1]})`);
    
    if (analysis.overall >= 85) {
        insights.push("Excellent overall performance - competitive exam preparation recommended");
    } else if (analysis.overall >= 75) {
        insights.push("Good academic foundation - focus on strengthening weak areas");
    }
    
    return insights;
}

// Enhanced error handling and user feedback
function showError(message, element) {
    element.innerHTML = `
        <div class="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded relative">
            <span class="block sm:inline">${message}</span>
        </div>
    `;
}

function showSuccess(message, element) {
    element.innerHTML = `
        <div class="bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded relative">
            <span class="block sm:inline">${message}</span>
        </div>
    `;
}

// Export functionality for results
function exportResults() {
    const results = {
        extractedData,
        timestamp: new Date().toISOString(),
        grade: currentGrade
    };
    
    const blob = new Blob([JSON.stringify(results, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `academic-analysis-${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// Add export button to results section
function addExportButton() {
    const aiResults = document.getElementById('ai-results');
    if (aiResults && !document.getElementById('export-btn')) {
        const exportBtn = document.createElement('button');
        exportBtn.id = 'export-btn';
        exportBtn.className = 'mt-4 bg-green-600 hover:bg-green-700 text-white font-semibold py-2 px-4 rounded-lg';
        exportBtn.innerHTML = '<i class="fas fa-download mr-2"></i>Export Results';
        exportBtn.onclick = exportResults;
        aiResults.appendChild(exportBtn);
    }
}

// Enhanced OCR preprocessing
function preprocessImage(canvas, ctx) {
    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const data = imageData.data;
    
    // Convert to grayscale and enhance contrast
    for (let i = 0; i < data.length; i += 4) {
        const gray = data[i] * 0.299 + data[i + 1] * 0.587 + data[i + 2] * 0.114;
        const enhanced = gray > 128 ? 255 : 0; // Threshold for better OCR
        
        data[i] = enhanced;     // Red
        data[i + 1] = enhanced; // Green  
        data[i + 2] = enhanced; // Blue
    }
    
    ctx.putImageData(imageData, 0, 0);
    return canvas;
}

// Progressive Web App features
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js')
            .then((registration) => {
                console.log('SW registered: ', registration);
            })
            .catch((registrationError) => {
                console.log('SW registration failed: ', registrationError);
            });
    });
}

// Accessibility improvements
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        const modal = document.getElementById('api-info-modal');
        if (!modal.classList.contains('hidden')) {
            closeApiModal();
        }
    }
});

// Auto-save functionality
function autoSaveResults() {
    if (extractedData && Object.keys(extractedData).length > 0) {
        const savedData = {
            data: extractedData,
            timestamp: Date.now(),
            grade: currentGrade
        };
        // Note: localStorage is not available in Claude artifacts, but this would work in a real environment
        console.log('Results would be auto-saved:', savedData);
    }
}

// Call auto-save every 30 seconds if there's data
setInterval(autoSaveResults, 30000);
</script>
</body>
</html>
"""
CAREER_EXPLORATION_HTML="""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Career Explorer</title>
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
        
        :root {
            --primary-bg: #fafbfc;
            --secondary-bg: #ffffff;
            --text-primary: #1f2937;
            --text-secondary: #6b7280;
            --border-color: #e5e7eb;
            --shadow-light: rgba(0, 0, 0, 0.05);
            --shadow-medium: rgba(0, 0, 0, 0.1);
            --gradient-start: #667eea;
            --gradient-end: #764ba2;
        }

        @media (prefers-color-scheme: dark) {
            :root {
                --primary-bg: #0f172a;
                --secondary-bg: #1e293b;
                --text-primary: #f1f5f9;
                --text-secondary: #94a3b8;
                --border-color: #334155;
                --shadow-light: rgba(0, 0, 0, 0.2);
                --shadow-medium: rgba(0, 0, 0, 0.3);
            }
        }

        body {
            font-family: 'Inter', sans-serif;
            background: linear-gradient(135deg, var(--primary-bg) 0%, #f8fafc 100%);
            color: var(--text-primary);
            transition: all 0.3s ease;
            min-height: 100vh;
        }

        .main-container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 24px;
            min-height: 100vh;
        }

        .card {
            background: var(--secondary-bg);
            border-radius: 20px;
            box-shadow: 0 4px 20px var(--shadow-light);
            border: 1px solid var(--border-color);
            padding: 24px;
            cursor: pointer;
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
        }

        .card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 3px;
            background: linear-gradient(90deg, var(--gradient-start), var(--gradient-end));
            transform: scaleX(0);
            transition: transform 0.3s ease;
        }

        .card:hover::before {
            transform: scaleX(1);
        }

        .card:hover {
            transform: translateY(-8px) scale(1.02);
            box-shadow: 0 20px 40px var(--shadow-medium);
            border-color: rgba(103, 126, 234, 0.3);
        }

        .career-card {
            background: linear-gradient(135deg, var(--secondary-bg) 0%, rgba(255, 255, 255, 0.8) 100%);
            backdrop-filter: blur(10px);
        }

        .graph-container {
            height: 120px;
            width: 100%;
            margin-top: 20px;
            border-radius: 12px;
            background: linear-gradient(135deg, rgba(103, 126, 234, 0.05) 0%, rgba(118, 75, 162, 0.05) 100%);
            padding: 10px;
        }

        .icon-bg {
            width: 70px;
            height: 70px;
            border-radius: 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: linear-gradient(135deg, rgba(103, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
            transition: all 0.3s ease;
        }

        .card:hover .icon-bg {
            transform: scale(1.1);
            background: linear-gradient(135deg, rgba(103, 126, 234, 0.2) 0%, rgba(118, 75, 162, 0.2) 100%);
        }

        .career-details-container {
            display: none;
            animation: fadeInUp 0.5s ease-out;
        }

        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(30px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .btn-back {
            background: linear-gradient(135deg, var(--gradient-start), var(--gradient-end));
            color: white;
            padding: 12px 24px;
            border-radius: 12px;
            font-weight: 600;
            transition: all 0.3s ease;
            border: none;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }

        .btn-back:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(103, 126, 234, 0.3);
        }

        .section-title {
            background: linear-gradient(135deg, var(--gradient-start), var(--gradient-end));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            font-weight: 800;
            text-align: center;
            margin-bottom: 3rem;
        }

        .skill-badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.875rem;
            font-weight: 500;
            margin: 2px;
        }

        .skill-excellent { background: rgba(34, 197, 94, 0.1); color: #16a34a; }
        .skill-strong { background: rgba(59, 130, 246, 0.1); color: #2563eb; }
        .skill-developing { background: rgba(245, 158, 11, 0.1); color: #d97706; }
        .skill-potential { background: rgba(139, 92, 246, 0.1); color: #7c3aed; }

        .timeline-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            position: absolute;
            left: -6px;
            top: 8px;
        }

        .card-header {
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 16px;
            margin-bottom: 20px;
        }

        .floating-particles {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: -1;
        }

        .particle {
            position: absolute;
            width: 4px;
            height: 4px;
            background: rgba(103, 126, 234, 0.3);
            border-radius: 50%;
            animation: float 6s ease-in-out infinite;
        }

        @keyframes float {
            0%, 100% { transform: translateY(0px) rotate(0deg); }
            50% { transform: translateY(-20px) rotate(180deg); }
        }

        .stats-container {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 16px;
            margin-top: 16px;
        }

        .stat-item {
            text-align: center;
            padding: 12px;
            background: rgba(103, 126, 234, 0.05);
            border-radius: 12px;
            border: 1px solid rgba(103, 126, 234, 0.1);
        }

        .chart-legend {
            display: flex;
            justify-content: center;
            gap: 16px;
            margin-top: 12px;
            flex-wrap: wrap;
        }

        .legend-item {
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 0.875rem;
            color: var(--text-secondary);
        }

        .legend-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
        }
    </style>
</head>
<body>
    <!-- Floating Particles Background -->
    <div class="floating-particles">
        <div class="particle" style="left: 10%; animation-delay: 0s;"></div>
        <div class="particle" style="left: 20%; animation-delay: 1s;"></div>
        <div class="particle" style="left: 30%; animation-delay: 2s;"></div>
        <div class="particle" style="left: 40%; animation-delay: 3s;"></div>
        <div class="particle" style="left: 50%; animation-delay: 4s;"></div>
        <div class="particle" style="left: 60%; animation-delay: 5s;"></div>
        <div class="particle" style="left: 70%; animation-delay: 0.5s;"></div>
        <div class="particle" style="left: 80%; animation-delay: 1.5s;"></div>
        <div class="particle" style="left: 90%; animation-delay: 2.5s;"></div>
    </div>

    <!-- Main Content Container -->
    <div class="main-container">
        
        <!-- Career Search and Filter -->
        <div id="career-selection-view">
            <h1 class="text-4xl md:text-6xl font-bold section-title">Discover Your Future</h1>
            <p class="text-xl text-center mb-12 text-gray-600">Explore AI-powered career insights tailored to your journey</p>

            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-8">

                <div class="card career-card flex items-center p-6" data-career="Engineering">
                    <div class="icon-bg mr-6">
                        <i class="fas fa-rocket text-3xl" style="color: #667eea;"></i>
                    </div>
                    <div>
                        <h3 class="text-xl font-bold text-gray-800 mb-2">Engineering</h3>
                        <p class="text-sm text-gray-600">Build the future with innovation</p>
                        <div class="flex gap-2 mt-2">
                            <span class="skill-badge skill-excellent">High Demand</span>
                        </div>
                    </div>
                </div>

                <div class="card career-card flex items-center p-6" data-career="Medical">
                    <div class="icon-bg mr-6">
                        <i class="fas fa-heartbeat text-3xl" style="color: #ef4444;"></i>
                    </div>
                    <div>
                        <h3 class="text-xl font-bold text-gray-800 mb-2">Medical & Healthcare</h3>
                        <p class="text-sm text-gray-600">Heal and care for humanity</p>
                        <div class="flex gap-2 mt-2">
                            <span class="skill-badge skill-strong">Essential</span>
                        </div>
                    </div>
                </div>

                <div class="card career-card flex items-center p-6" data-career="Business">
                    <div class="icon-bg mr-6">
                        <i class="fas fa-chart-trending-up text-3xl" style="color: #22c55e;"></i>
                    </div>
                    <div>
                        <h3 class="text-xl font-bold text-gray-800 mb-2">Business & Finance</h3>
                        <p class="text-sm text-gray-600">Drive economic growth</p>
                        <div class="flex gap-2 mt-2">
                            <span class="skill-badge skill-excellent">Growing</span>
                        </div>
                    </div>
                </div>

                <div class="card career-card flex items-center p-6" data-career="Arts">
                    <div class="icon-bg mr-6">
                        <i class="fas fa-palette text-3xl" style="color: #f59e0b;"></i>
                    </div>
                    <div>
                        <h3 class="text-xl font-bold text-gray-800 mb-2">Creative Arts</h3>
                        <p class="text-sm text-gray-600">Express and inspire through creativity</p>
                        <div class="flex gap-2 mt-2">
                            <span class="skill-badge skill-potential">Digital Focus</span>
                        </div>
                    </div>
                </div>

                <div class="card career-card flex items-center p-6" data-career="IT">
                    <div class="icon-bg mr-6">
                        <i class="fas fa-code text-3xl" style="color: #8b5cf6;"></i>
                    </div>
                    <div>
                        <h3 class="text-xl font-bold text-gray-800 mb-2">IT & Software</h3>
                        <p class="text-sm text-gray-600">Shape the digital world</p>
                        <div class="flex gap-2 mt-2">
                            <span class="skill-badge skill-excellent">AI Era</span>
                        </div>
                    </div>
                </div>

                <div class="card career-card flex items-center p-6" data-career="Science">
                    <div class="icon-bg mr-6">
                        <i class="fas fa-atom text-3xl" style="color: #ec4899;"></i>
                    </div>
                    <div>
                        <h3 class="text-xl font-bold text-gray-800 mb-2">Science & Research</h3>
                        <p class="text-sm text-gray-600">Discover and innovate</p>
                        <div class="flex gap-2 mt-2">
                            <span class="skill-badge skill-strong">Research Focus</span>
                        </div>
                    </div>
                </div>
                
            </div>
        </div>
        
        <!-- Detailed Career View -->
        <div id="detailed-career-view" class="career-details-container">
            <button id="back-button" class="btn-back mb-8">
                <i class="fas fa-arrow-left"></i>
                Back to Careers
            </button>
            
            <h1 id="career-title" class="text-4xl md:text-5xl font-bold section-title mb-12">Career Field Title</h1>

            <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <!-- Past Card -->
                <div class="card">
                    <div class="card-header">
                        <div class="flex items-center">
                            <div class="w-14 h-14 icon-bg mr-4">
                                <i class="fas fa-history text-2xl" style="color: #8b5cf6;"></i>
                            </div>
                            <div>
                                <h2 class="text-xl font-bold text-gray-800">Foundation Built</h2>
                                <p class="text-sm text-gray-600">Your academic journey so far</p>
                            </div>
                        </div>
                    </div>
                    <div id="past-content" class="space-y-4"></div>
                    <div class="graph-container">
                        <svg id="past-graph" width="100%" height="100%"></svg>
                        <div class="chart-legend">
                            <div class="legend-item">
                                <div class="legend-dot" style="background: #8b5cf6;"></div>
                                <span>Academic Progress</span>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Present Card -->
                <div class="card">
                    <div class="card-header">
                        <div class="flex items-center">
                            <div class="w-14 h-14 icon-bg mr-4">
                                <i class="fas fa-compass text-2xl" style="color: #3b82f6;"></i>
                            </div>
                            <div>
                                <h2 class="text-xl font-bold text-gray-800">Current Path</h2>
                                <p class="text-sm text-gray-600">Active learning & exploration</p>
                            </div>
                        </div>
                    </div>
                    <div id="present-content" class="space-y-4"></div>
                    <div class="graph-container">
                        <svg id="present-graph" width="100%" height="100%"></svg>
                        <div class="chart-legend">
                            <div class="legend-item">
                                <div class="legend-dot" style="background: #3b82f6;"></div>
                                <span>Skill Development</span>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Future Card -->
                <div class="card">
                    <div class="card-header">
                        <div class="flex items-center">
                            <div class="w-14 h-14 icon-bg mr-4">
                                <i class="fas fa-rocket text-2xl" style="color: #22c55e;"></i>
                            </div>
                            <div>
                                <h2 class="text-xl font-bold text-gray-800">AI-Powered Roadmap</h2>
                                <p class="text-sm text-gray-600">Personalized career trajectory</p>
                            </div>
                        </div>
                    </div>
                    <div id="future-content" class="space-y-4"></div>
                    <div class="graph-container">
                        <svg id="future-graph" width="100%" height="100%"></svg>
                        <div class="chart-legend">
                            <div class="legend-item">
                                <div class="legend-dot" style="background: #22c55e;"></div>
                                <span>Career Growth</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

    </div>

    <script>
        // Enhanced career data with real-world, current information
        const careerData = {
            "Engineering": {
                title: "Engineering",
                past: {
                    content: `
                        <div class="stats-container">
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-purple-600">92%</div>
                                <div class="text-xs text-gray-600">Math Score</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-purple-600">88%</div>
                                <div class="text-xs text-gray-600">Physics</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-purple-600">85%</div>
                                <div class="text-xs text-gray-600">Chemistry</div>
                            </div>
                        </div>
                        <p class="text-gray-600 mb-3">Strong foundation in STEM subjects</p>
                        <div class="space-y-2">
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Problem Solving</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Logical Thinking</span>
                                <span class="skill-badge skill-strong">Strong</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Technical Aptitude</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                        </div>
                    `,
                    graphData: [75, 82, 88, 91, 94, 96],
                    color: "#8b5cf6"
                },
                present: {
                    content: `
                        <p class="text-gray-600 mb-3">Current market trends & opportunities</p>
                        <div class="space-y-3">
                            <div class="p-3 bg-blue-50 rounded-lg border-l-4 border-blue-400">
                                <div class="font-semibold text-blue-800">🚀 Space Tech Boom</div>
                                <div class="text-sm text-blue-600">ISRO projects, SpaceX collaborations growing</div>
                            </div>
                            <div class="p-3 bg-green-50 rounded-lg border-l-4 border-green-400">
                                <div class="font-semibold text-green-800">⚡ Clean Energy</div>
                                <div class="text-sm text-green-600">Solar, wind, hydrogen sectors expanding</div>
                            </div>
                            <div class="p-3 bg-purple-50 rounded-lg border-l-4 border-purple-400">
                                <div class="font-semibold text-purple-800">🤖 Industry 4.0</div>
                                <div class="text-sm text-purple-600">AI integration in manufacturing</div>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="text-sm font-semibold text-gray-700 mb-2">Recommended Actions:</div>
                            <ul class="text-sm text-gray-600 space-y-1">
                                <li>• Join robotics/coding clubs</li>
                                <li>• Learn CAD software (AutoCAD, SolidWorks)</li>
                                <li>• Participate in hackathons</li>
                            </ul>
                        </div>
                    `,
                    graphData: [80, 85, 90, 93, 95, 97],
                    color: "#3b82f6"
                },
                future: {
                    content: `
                        <p class="text-gray-600 mb-3">AI-analyzed career predictions for 2025-2035</p>
                        <div class="space-y-3">
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-green-50 to-blue-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Aerospace Engineer</div>
                                    <div class="text-sm text-gray-600">₹15-40L avg salary</div>
                                </div>
                                <span class="skill-badge skill-excellent">95% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-purple-50 to-pink-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">AI/Robotics Engineer</div>
                                    <div class="text-sm text-gray-600">₹20-60L avg salary</div>
                                </div>
                                <span class="skill-badge skill-strong">88% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-yellow-50 to-orange-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Renewable Energy Engineer</div>
                                    <div class="text-sm text-gray-600">₹12-35L avg salary</div>
                                </div>
                                <span class="skill-badge skill-potential">82% Match</span>
                            </div>
                        </div>
                        <div class="mt-4 p-3 bg-gradient-to-r from-indigo-50 to-purple-50 rounded-lg">
                            <div class="text-sm font-semibold text-indigo-800 mb-1">💡 AI Insight</div>
                            <div class="text-sm text-indigo-600">Based on your profile, you're 3x more likely to excel in emerging tech fields</div>
                        </div>
                    `,
                    graphData: [85, 90, 94, 97, 99, 100],
                    color: "#22c55e"
                }
            },
            "Medical": {
                title: "Medical & Healthcare",
                past: {
                    content: `
                        <div class="stats-container">
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-red-600">94%</div>
                                <div class="text-xs text-gray-600">Biology</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-red-600">89%</div>
                                <div class="text-xs text-gray-600">Chemistry</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-red-600">91%</div>
                                <div class="text-xs text-gray-600">English</div>
                            </div>
                        </div>
                        <p class="text-gray-600 mb-3">Strong foundation in life sciences</p>
                        <div class="space-y-2">
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Analytical Skills</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Empathy & Care</span>
                                <span class="skill-badge skill-strong">Strong</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Memory & Retention</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                        </div>
                    `,
                    graphData: [82, 86, 90, 93, 95, 97],
                    color: "#ef4444"
                },
                present: {
                    content: `
                        <p class="text-gray-600 mb-3">Healthcare evolution & current opportunities</p>
                        <div class="space-y-3">
                            <div class="p-3 bg-red-50 rounded-lg border-l-4 border-red-400">
                                <div class="font-semibold text-red-800">🏥 Telemedicine Growth</div>
                                <div class="text-sm text-red-600">Digital health platforms expanding rapidly</div>
                            </div>
                            <div class="p-3 bg-blue-50 rounded-lg border-l-4 border-blue-400">
                                <div class="font-semibold text-blue-800">🧬 Personalized Medicine</div>
                                <div class="text-sm text-blue-600">Genomics & precision therapy advancement</div>
                            </div>
                            <div class="p-3 bg-green-50 rounded-lg border-l-4 border-green-400">
                                <div class="font-semibold text-green-800">🤖 Medical AI</div>
                                <div class="text-sm text-green-600">AI diagnostics & robotic surgery</div>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="text-sm font-semibold text-gray-700 mb-2">Preparation Tips:</div>
                            <ul class="text-sm text-gray-600 space-y-1">
                                <li>• NEET preparation intensively</li>
                                <li>• Volunteer at local clinics</li>
                                <li>• Learn medical terminology</li>
                            </ul>
                        </div>
                    `,
                    graphData: [85, 88, 91, 94, 96, 98],
                    color: "#f87171"
                },
                future: {
                    content: `
                        <p class="text-gray-600 mb-3">Healthcare careers shaped by technology</p>
                        <div class="space-y-3">
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-red-50 to-pink-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Digital Health Specialist</div>
                                    <div class="text-sm text-gray-600">₹25-70L avg salary</div>
                                </div>
                                <span class="skill-badge skill-excellent">92% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Genetic Counselor</div>
                                    <div class="text-sm text-gray-600">₹18-45L avg salary</div>
                                </div>
                                <span class="skill-badge skill-strong">87% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-green-50 to-teal-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Medical Data Scientist</div>
                                    <div class="text-sm text-gray-600">₹22-55L avg salary</div>
                                </div>
                                <span class="skill-badge skill-potential">83% Match</span>
                            </div>
                        </div>
                        <div class="mt-4 p-3 bg-gradient-to-r from-red-50 to-pink-50 rounded-lg">
                            <div class="text-sm font-semibold text-red-800 mb-1">💡 AI Insight</div>
                            <div class="text-sm text-red-600">Healthcare is digitalizing rapidly - combining medical knowledge with tech skills will be crucial</div>
                        </div>
                    `,
                    graphData: [88, 91, 94, 96, 98, 100],
                    color: "#dc2626"
                }
            },
            "Business": {
                title: "Business & Finance",
                past: {
                    content: `
                        <div class="stats-container">
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-green-600">87%</div>
                                <div class="text-xs text-gray-600">Economics</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-green-600">90%</div>
                                <div class="text-xs text-gray-600">Accounts</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-green-600">85%</div>
                                <div class="text-xs text-gray-600">Math</div>
                            </div>
                        </div>
                        <p class="text-gray-600 mb-3">Strong analytical and communication foundation</p>
                        <div class="space-y-2">
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Leadership</span>
                                <span class="skill-badge skill-strong">Strong</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Communication</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Strategic Thinking</span>
                                <span class="skill-badge skill-developing">Developing</span>
                            </div>
                        </div>
                    `,
                    graphData: [78, 82, 86, 88, 91, 93],
                    color: "#16a34a"
                },
                present: {
                    content: `
                        <p class="text-gray-600 mb-3">Business landscape transformation</p>
                        <div class="space-y-3">
                            <div class="p-3 bg-green-50 rounded-lg border-l-4 border-green-400">
                                <div class="font-semibold text-green-800">💰 FinTech Revolution</div>
                                <div class="text-sm text-green-600">Digital payments, crypto, blockchain</div>
                            </div>
                            <div class="p-3 bg-blue-50 rounded-lg border-l-4 border-blue-400">
                                <div class="font-semibold text-blue-800">🛒 E-commerce Growth</div>
                                <div class="text-sm text-blue-600">D2C brands, quick commerce booming</div>
                            </div>
                            <div class="p-3 bg-purple-50 rounded-lg border-l-4 border-purple-400">
                                <div class="font-semibold text-purple-800">📊 Data-Driven Decisions</div>
                                <div class="text-sm text-purple-600">Analytics crucial for business success</div>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="text-sm font-semibold text-gray-700 mb-2">Current Actions:</div>
                            <ul class="text-sm text-gray-600 space-y-1">
                                <li>• Start a mini business project</li>
                                <li>• Learn Excel & Power BI</li>
                                <li>• Follow business news daily</li>
                            </ul>
                        </div>
                    `,
                    graphData: [82, 86, 90, 93, 95, 97],
                    color: "#22c55e"
                },
                future: {
                    content: `
                        <p class="text-gray-600 mb-3">Future business roles in digital economy</p>
                        <div class="space-y-3">
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-green-50 to-emerald-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">FinTech Product Manager</div>
                                    <div class="text-sm text-gray-600">₹30-80L avg salary</div>
                                </div>
                                <span class="skill-badge skill-excellent">91% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-blue-50 to-cyan-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Digital Marketing Strategist</div>
                                    <div class="text-sm text-gray-600">₹15-45L avg salary</div>
                                </div>
                                <span class="skill-badge skill-strong">86% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-purple-50 to-violet-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Business Intelligence Analyst</div>
                                    <div class="text-sm text-gray-600">₹18-50L avg salary</div>
                                </div>
                                <span class="skill-badge skill-potential">81% Match</span>
                            </div>
                        </div>
                        <div class="mt-4 p-3 bg-gradient-to-r from-green-50 to-blue-50 rounded-lg">
                            <div class="text-sm font-semibold text-green-800 mb-1">💡 AI Insight</div>
                            <div class="text-sm text-green-600">Business + Technology fusion creates highest-paying opportunities in next decade</div>
                        </div>
                    `,
                    graphData: [85, 88, 92, 95, 97, 100],
                    color: "#15803d"
                }
            },
            "Arts": {
                title: "Creative Arts",
                past: {
                    content: `
                        <div class="stats-container">
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-yellow-600">92%</div>
                                <div class="text-xs text-gray-600">Art & Design</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-yellow-600">88%</div>
                                <div class="text-xs text-gray-600">English</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-yellow-600">85%</div>
                                <div class="text-xs text-gray-600">History</div>
                            </div>
                        </div>
                        <p class="text-gray-600 mb-3">Strong creative and cultural foundation</p>
                        <div class="space-y-2">
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Creativity</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Visual Thinking</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Attention to Detail</span>
                                <span class="skill-badge skill-strong">Strong</span>
                            </div>
                        </div>
                    `,
                    graphData: [75, 80, 85, 88, 91, 94],
                    color: "#ca8a04"
                },
                present: {
                    content: `
                        <p class="text-gray-600 mb-3">Creative industry digital transformation</p>
                        <div class="space-y-3">
                            <div class="p-3 bg-yellow-50 rounded-lg border-l-4 border-yellow-400">
                                <div class="font-semibold text-yellow-800">🎨 Digital Art Boom</div>
                                <div class="text-sm text-yellow-600">NFTs, digital galleries, AR/VR art</div>
                            </div>
                            <div class="p-3 bg-purple-50 rounded-lg border-l-4 border-purple-400">
                                <div class="font-semibold text-purple-800">📱 UX/UI Design</div>
                                <div class="text-sm text-purple-600">High demand for app/web designers</div>
                            </div>
                            <div class="p-3 bg-red-50 rounded-lg border-l-4 border-red-400">
                                <div class="font-semibold text-red-800">🎬 Content Creation</div>
                                <div class="text-sm text-red-600">YouTube, Instagram, TikTok creators</div>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="text-sm font-semibold text-gray-700 mb-2">Build Skills Now:</div>
                            <ul class="text-sm text-gray-600 space-y-1">
                                <li>• Master Adobe Creative Suite</li>
                                <li>• Build online portfolio</li>
                                <li>• Start content creation</li>
                            </ul>
                        </div>
                    `,
                    graphData: [83, 87, 90, 93, 95, 97],
                    color: "#eab308"
                },
                future: {
                    content: `
                        <p class="text-gray-600 mb-3">Creative careers in digital-first world</p>
                        <div class="space-y-3">
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-yellow-50 to-orange-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">UX/UI Designer</div>
                                    <div class="text-sm text-gray-600">₹20-60L avg salary</div>
                                </div>
                                <span class="skill-badge skill-excellent">94% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-purple-50 to-pink-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Motion Graphics Designer</div>
                                    <div class="text-sm text-gray-600">₹15-40L avg salary</div>
                                </div>
                                <span class="skill-badge skill-strong">89% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-red-50 to-pink-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Creative Director</div>
                                    <div class="text-sm text-gray-600">₹25-70L avg salary</div>
                                </div>
                                <span class="skill-badge skill-potential">85% Match</span>
                            </div>
                        </div>
                        <div class="mt-4 p-3 bg-gradient-to-r from-yellow-50 to-pink-50 rounded-lg">
                            <div class="text-sm font-semibold text-yellow-800 mb-1">💡 AI Insight</div>
                            <div class="text-sm text-yellow-600">Creative + Tech skills combination will be most valuable in AI-assisted design era</div>
                        </div>
                    `,
                    graphData: [87, 90, 93, 95, 97, 99],
                    color: "#f59e0b"
                }
            },
            "IT": {
                title: "IT & Software Development",
                past: {
                    content: `
                        <div class="stats-container">
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-purple-600">95%</div>
                                <div class="text-xs text-gray-600">Computer Sci</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-purple-600">93%</div>
                                <div class="text-xs text-gray-600">Mathematics</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-purple-600">89%</div>
                                <div class="text-xs text-gray-600">Physics</div>
                            </div>
                        </div>
                        <p class="text-gray-600 mb-3">Exceptional technical aptitude</p>
                        <div class="space-y-2">
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Logical Thinking</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Problem Solving</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Algorithm Design</span>
                                <span class="skill-badge skill-strong">Strong</span>
                            </div>
                        </div>
                    `,
                    graphData: [88, 91, 94, 96, 98, 99],
                    color: "#9333ea"
                },
                present: {
                    content: `
                        <p class="text-gray-600 mb-3">Tech industry current landscape</p>
                        <div class="space-y-3">
                            <div class="p-3 bg-purple-50 rounded-lg border-l-4 border-purple-400">
                                <div class="font-semibold text-purple-800">🤖 AI/ML Revolution</div>
                                <div class="text-sm text-purple-600">ChatGPT, LLMs, computer vision boom</div>
                            </div>
                            <div class="p-3 bg-blue-50 rounded-lg border-l-4 border-blue-400">
                                <div class="font-semibold text-blue-800">☁️ Cloud Computing</div>
                                <div class="text-sm text-blue-600">AWS, Azure, GCP skills in demand</div>
                            </div>
                            <div class="p-3 bg-green-50 rounded-lg border-l-4 border-green-400">
                                <div class="font-semibold text-green-800">🔒 Cybersecurity</div>
                                <div class="text-sm text-green-600">Critical need for security experts</div>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="text-sm font-semibold text-gray-700 mb-2">Priority Learning:</div>
                            <ul class="text-sm text-gray-600 space-y-1">
                                <li>• Master Python, JavaScript, React</li>
                                <li>• Build GitHub portfolio</li>
                                <li>• Contribute to open source</li>
                            </ul>
                        </div>
                    `,
                    graphData: [90, 93, 95, 97, 98, 99],
                    color: "#c084fc"
                },
                future: {
                    content: `
                        <p class="text-gray-600 mb-3">Next-gen tech roles & opportunities</p>
                        <div class="space-y-3">
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-purple-50 to-indigo-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">AI/ML Engineer</div>
                                    <div class="text-sm text-gray-600">₹35-100L avg salary</div>
                                </div>
                                <span class="skill-badge skill-excellent">96% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-blue-50 to-cyan-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">DevOps Engineer</div>
                                    <div class="text-sm text-gray-600">₹25-75L avg salary</div>
                                </div>
                                <span class="skill-badge skill-strong">91% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-green-50 to-teal-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Blockchain Developer</div>
                                    <div class="text-sm text-gray-600">₹30-90L avg salary</div>
                                </div>
                                <span class="skill-badge skill-potential">87% Match</span>
                            </div>
                        </div>
                        <div class="mt-4 p-3 bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg">
                            <div class="text-sm font-semibold text-purple-800 mb-1">💡 AI Insight</div>
                            <div class="text-sm text-purple-600">You're entering tech at the perfect time - AI will amplify your coding abilities, not replace them</div>
                        </div>
                    `,
                    graphData: [92, 94, 96, 98, 99, 100],
                    color: "#8b5cf6"
                }
            },
            "Science": {
                title: "Science & Research",
                past: {
                    content: `
                        <div class="stats-container">
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-pink-600">96%</div>
                                <div class="text-xs text-gray-600">Biology</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-pink-600">91%</div>
                                <div class="text-xs text-gray-600">Chemistry</div>
                            </div>
                            <div class="stat-item">
                                <div class="text-2xl font-bold text-pink-600">88%</div>
                                <div class="text-xs text-gray-600">Physics</div>
                            </div>
                        </div>
                        <p class="text-gray-600 mb-3">Outstanding scientific reasoning abilities</p>
                        <div class="space-y-2">
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Research Skills</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Data Analysis</span>
                                <span class="skill-badge skill-strong">Strong</span>
                            </div>
                            <div class="flex items-center justify-between">
                                <span class="text-sm">Critical Thinking</span>
                                <span class="skill-badge skill-excellent">Excellent</span>
                            </div>
                        </div>
                    `,
                    graphData: [85, 88, 91, 94, 96, 97],
                    color: "#db2777"
                },
                present: {
                    content: `
                        <p class="text-gray-600 mb-3">Science frontiers & breakthrough areas</p>
                        <div class="space-y-3">
                            <div class="p-3 bg-pink-50 rounded-lg border-l-4 border-pink-400">
                                <div class="font-semibold text-pink-800">🧬 CRISPR & Gene Editing</div>
                                <div class="text-sm text-pink-600">Revolutionary biotechnology advances</div>
                            </div>
                            <div class="p-3 bg-blue-50 rounded-lg border-l-4 border-blue-400">
                                <div class="font-semibold text-blue-800">🌍 Climate Science</div>
                                <div class="text-sm text-blue-600">Urgent need for environmental solutions</div>
                            </div>
                            <div class="p-3 bg-purple-50 rounded-lg border-l-4 border-purple-400">
                                <div class="font-semibold text-purple-800">🚀 Space Research</div>
                                <div class="text-sm text-purple-600">Mars missions, space exploration</div>
                            </div>
                        </div>
                        <div class="mt-4">
                            <div class="text-sm font-semibold text-gray-700 mb-2">Research Preparation:</div>
                            <ul class="text-sm text-gray-600 space-y-1">
                                <li>• Join science olympiads</li>
                                <li>• Learn R/Python for data analysis</li>
                                <li>• Participate in research projects</li>
                            </ul>
                        </div>
                    `,
                    graphData: [87, 90, 93, 95, 97, 98],
                    color: "#ec4899"
                },
                future: {
                    content: `
                        <p class="text-gray-600 mb-3">Future of scientific research & discovery</p>
                        <div class="space-y-3">
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-pink-50 to-rose-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Computational Biologist</div>
                                    <div class="text-sm text-gray-600">₹30-80L avg salary</div>
                                </div>
                                <span class="skill-badge skill-excellent">93% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Climate Data Scientist</div>
                                    <div class="text-sm text-gray-600">₹25-65L avg salary</div>
                                </div>
                                <span class="skill-badge skill-strong">88% Match</span>
                            </div>
                            <div class="flex items-center justify-between p-3 bg-gradient-to-r from-purple-50 to-violet-50 rounded-lg">
                                <div>
                                    <div class="font-semibold text-gray-800">Pharmaceutical Researcher</div>
                                    <div class="text-sm text-gray-600">₹20-55L avg salary</div>
                                </div>
                                <span class="skill-badge skill-potential">84% Match</span>
                            </div>
                        </div>
                        <div class="mt-4 p-3 bg-gradient-to-r from-pink-50 to-purple-50 rounded-lg">
                            <div class="text-sm font-semibold text-pink-800 mb-1">💡 AI Insight</div>
                            <div class="text-sm text-pink-600">Science + AI integration will accelerate discoveries - perfect timing for your career</div>
                        </div>
                    `,
                    graphData: [90, 92, 95, 97, 98, 100],
                    color: "#f43f5e"
                }
            }
        };

        // Enhanced graph generation with modern styling
        function generateGraph(elementId, data, color) {
            const svg = document.getElementById(elementId);
            if (!svg) return;

            // Clear previous content
            while (svg.firstChild) {
                svg.removeChild(svg.firstChild);
            }

            const width = svg.clientWidth;
            const height = svg.clientHeight;
            const padding = 20;
            const maxVal = Math.max(...data);
            const minVal = Math.min(...data);

            // Create gradient definition
            const defs = document.createElementNS("http://www.w3.org/2000/svg", "defs");
            const gradient = document.createElementNS("http://www.w3.org/2000/svg", "linearGradient");
            gradient.setAttribute("id", `gradient-${elementId}`);
            gradient.setAttribute("x1", "0%");
            gradient.setAttribute("y1", "0%");
            gradient.setAttribute("x2", "0%");
            gradient.setAttribute("y2", "100%");

            const stop1 = document.createElementNS("http://www.w3.org/2000/svg", "stop");
            stop1.setAttribute("offset", "0%");
            stop1.setAttribute("stop-color", color);
            stop1.setAttribute("stop-opacity", "0.4");

            const stop2 = document.createElementNS("http://www.w3.org/2000/svg", "stop");
            stop2.setAttribute("offset", "100%");
            stop2.setAttribute("stop-color", color);
            stop2.setAttribute("stop-opacity", "0.1");

            gradient.appendChild(stop1);
            gradient.appendChild(stop2);
            defs.appendChild(gradient);
            svg.appendChild(defs);

            // Calculate points
            const points = data.map((d, i) => {
                const x = (i / (data.length - 1)) * (width - 2 * padding) + padding;
                const y = height - ((d - minVal) / (maxVal - minVal) * (height - 2 * padding)) - padding;
                return {x, y, value: d};
            });

            const pathString = points.map((point, i) => 
                `${i === 0 ? 'M' : 'L'} ${point.x},${point.y}`
            ).join(' ');

            // Create area fill
            const fillPath = document.createElementNS("http://www.w3.org/2000/svg", "path");
            fillPath.setAttribute("d", `${pathString} L${points[points.length-1].x},${height - padding} L${points[0].x},${height - padding} Z`);
            fillPath.setAttribute("fill", `url(#gradient-${elementId})`);
            fillPath.setAttribute("stroke", "none");

            // Create line
            const linePath = document.createElementNS("http://www.w3.org/2000/svg", "path");
            linePath.setAttribute("d", pathString);
            linePath.setAttribute("stroke", color);
            linePath.setAttribute("stroke-width", "3");
            linePath.setAttribute("fill", "none");
            linePath.setAttribute("stroke-linecap", "round");
            linePath.setAttribute("stroke-linejoin", "round");

            // Add data points
            points.forEach((point, i) => {
                const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
                circle.setAttribute("cx", point.x);
                circle.setAttribute("cy", point.y);
                circle.setAttribute("r", "4");
                circle.setAttribute("fill", color);
                circle.setAttribute("stroke", "#ffffff");
                circle.setAttribute("stroke-width", "2");
                circle.style.cursor = "pointer";
                
                // Add hover effect
                circle.addEventListener("mouseenter", () => {
                    circle.setAttribute("r", "6");
                    // You could add tooltip here
                });
                circle.addEventListener("mouseleave", () => {
                    circle.setAttribute("r", "4");
                });
                
                svg.appendChild(circle);
            });

            svg.appendChild(fillPath);
            svg.appendChild(linePath);

            // Add animation
            const totalLength = linePath.getTotalLength();
            linePath.style.strokeDasharray = totalLength;
            linePath.style.strokeDashoffset = totalLength;
            linePath.style.animation = "drawLine 2s ease-out forwards";
            
            // Add keyframes for animation
            if (!document.querySelector('#graph-animations')) {
                const style = document.createElement('style');
                style.id = 'graph-animations';
                style.textContent = `
                    @keyframes drawLine {
                        to {
                            stroke-dashoffset: 0;
                        }
                    }
                `;
                document.head.appendChild(style);
            }
        }

        // Enhanced show career details function
        function showCareerDetails(careerName) {
            const data = careerData[careerName];
            if (!data) return;

            document.getElementById('career-selection-view').style.display = 'none';
            const detailedView = document.getElementById('detailed-career-view');
            detailedView.style.display = 'block';

            document.getElementById('career-title').textContent = data.title + " Journey";
            document.getElementById('past-content').innerHTML = data.past.content;
            document.getElementById('present-content').innerHTML = data.present.content;
            document.getElementById('future-content').innerHTML = data.future.content;

            // Generate graphs with animation delay
            setTimeout(() => generateGraph('past-graph', data.past.graphData, data.past.color), 100);
            setTimeout(() => generateGraph('present-graph', data.present.graphData, data.present.color), 300);
            setTimeout(() => generateGraph('future-graph', data.future.graphData, data.future.color), 500);
        }

        // Function to go back to the main selection view
        function showCareerSelection() {
            document.getElementById('detailed-career-view').style.display = 'none';
            document.getElementById('career-selection-view').style.display = 'block';
        }

        // Enhanced event listeners with smooth interactions
        document.querySelectorAll('#career-selection-view .card').forEach(card => {
            card.addEventListener('click', () => {
                // Add click animation
                card.style.transform = 'scale(0.95)';
                setTimeout(() => {
                    card.style.transform = '';
                    showCareerDetails(card.dataset.career);
                }, 150);
            });

            // Enhanced hover effects
            card.addEventListener('mouseenter', () => {
                card.querySelector('.icon-bg').style.transform = 'scale(1.1) rotate(5deg)';
            });

            card.addEventListener('mouseleave', () => {
                card.querySelector('.icon-bg').style.transform = 'scale(1) rotate(0deg)';
            });
        });

        // Event listener for the back button
        document.getElementById('back-button').addEventListener('click', showCareerSelection);
        
        // Initial setup with entrance animations
        window.onload = function() {
            showCareerSelection();
            
            // Animate cards on load
            const cards = document.querySelectorAll('.career-card');
            cards.forEach((card, index) => {
                card.style.opacity = '0';
                card.style.transform = 'translateY(30px)';
                setTimeout(() => {
                    card.style.transition = 'all 0.6s ease-out';
                    card.style.opacity = '1';
                    card.style.transform = 'translateY(0)';
                }, index * 100);
            });

            // Animate floating particles
            const particles = document.querySelectorAll('.particle');
            particles.forEach(particle => {
                const randomX = Math.random() * 100;
                const randomDelay = Math.random() * 6;
                particle.style.left = randomX + '%';
                particle.style.animationDelay = randomDelay + 's';
            });
        };

        // Re-generate graphs on window resize to ensure responsiveness
        window.addEventListener('resize', () => {
            const titleElement = document.getElementById('career-title');
            if (titleElement && titleElement.textContent.includes('Journey')) {
                const careerName = titleElement.textContent.replace(' Journey', '');
                const data = careerData[careerName];
                if (data) {
                    generateGraph('past-graph', data.past.graphData, data.past.color);
                    generateGraph('present-graph', data.present.graphData, data.present.color);
                    generateGraph('future-graph', data.future.graphData, data.future.color);
                }
            }
        });

        // Add smooth scrolling and performance optimizations
        document.addEventListener('DOMContentLoaded', function() {
            // Intersection Observer for performance
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        entry.target.style.opacity = '1';
                        entry.target.style.transform = 'translateY(0)';
                    }
                });
            }, {
                threshold: 0.1,
                rootMargin: '50px'
            });

            // Observe elements for scroll animations
            document.querySelectorAll('.card').forEach(card => {
                observer.observe(card);
            });
        });

        // Add keyboard navigation
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                if (document.getElementById('detailed-career-view').style.display === 'block') {
                    showCareerSelection();
                }
            }
        });

        // Theme detection and adaptation
        function updateTheme() {
            const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
            document.body.classList.toggle('dark-theme', isDark);
        }

        // Listen for theme changes
        window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', updateTheme);
        updateTheme();

    </script>

</body>
</html>
"""
SKILL_ASSESSMENT_HTML="""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Skill Assessment</title>
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        body {
            font-family: 'Inter', sans-serif;
            background-color: #f0f4f8;
        }
        .container {
            max-width: 800px;
            margin: 40px auto;
            padding: 24px;
        }
        .card {
            background-color: #ffffff;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            padding: 32px;
        }
        .btn-category {
            padding: 12px 24px;
            border-radius: 9999px;
            font-weight: 600;
            transition: all 0.2s ease;
            cursor: pointer;
            border: 2px solid transparent;
        }
        .btn-category.active {
            background-color: #4338ca;
            color: white;
            border-color: #4338ca;
            box-shadow: 0 4px 15px rgba(67, 56, 202, 0.3);
        }
        .btn-category:hover:not(.active) {
            background-color: #e5e7eb;
        }
        .option-item {
            display: flex;
            align-items: center;
            padding: 16px;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s ease;
            border: 2px solid #e5e7eb;
            margin-bottom: 12px;
        }
        .option-item:hover {
            background-color: #f3f4f6;
            transform: translateY(-2px);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
        }
        .option-item.selected {
            border-color: #4338ca;
            background-color: #e0e7ff;
            color: #4338ca;
            font-weight: 600;
        }
        .option-item.correct {
            background-color: #d1fae5;
            border-color: #10b981;
            color: #10b981;
            font-weight: 700;
        }
        .option-item.incorrect {
            background-color: #fee2e2;
            border-color: #ef4444;
            color: #ef4444;
            font-weight: 700;
        }
        .submit-btn {
            background-image: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 12px 24px;
            border-radius: 9999px;
            font-weight: 700;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(118, 75, 162, 0.4);
        }
        .submit-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(118, 75, 162, 0.6);
        }
        .result-box {
            background-color: #f3f4f6;
            border-radius: 8px;
            padding: 20px;
            text-align: center;
        }
    </style>
</head>
<body class="bg-gray-100">

    <div class="container p-6 md:p-8">
        <h1 class="text-3xl md:text-4xl font-bold text-center mb-6 text-gray-800">Skill Assessment</h1>
        <p class="text-center text-gray-500 mb-8">Choose a category to test your skills and get instant feedback!</p>

        <!-- Category Selection -->
        <div id="category-selection" class="flex flex-wrap justify-center gap-4 mb-10">
            <button class="btn-category active" data-category="verbal">Verbal Reasoning</button>
            <button class="btn-category" data-category="quantitative">Quantitative Aptitude</button>
            <button class="btn-category" data-category="programming">Programming</button>
            <button class="btn-category" data-category="analytical">Analytical Skills</button>
            <button class="btn-category" data-category="creative">Creative Thinking</button>
            <button class="btn-category" data-category="communication">Communication</button>
        </div>

        <!-- Quiz Container -->
        <div id="quiz-container" class="card">
            
            <!-- Quiz questions will be dynamically inserted here -->
            <div id="quiz-content">
                <!-- Initial content/instructions -->
                <div id="initial-screen" class="text-center">
                    <h2 class="text-2xl font-bold text-gray-800 mb-4">Verbal Reasoning Quiz</h2>
                    <p class="text-gray-600 mb-6">This section will test your ability to understand, analyze, and interpret written information. Click 'Start Quiz' when you are ready!</p>
                    <button id="start-quiz-btn" class="submit-btn">Start Quiz</button>
                </div>
            </div>

            <!-- Score and Result Section (Initially hidden) -->
            <div id="result-screen" class="hidden text-center">
                <h2 class="text-2xl font-bold text-gray-800 mb-4">Quiz Complete!</h2>
                <div class="result-box">
                    <h3 class="text-xl font-bold text-gray-700">Your Score: <span id="final-score" class="text-purple-600">0/0</span></h3>
                    <p id="result-message" class="mt-4 text-lg text-gray-600"></p>
                </div>
                <button id="restart-quiz-btn" class="submit-btn mt-6">Try Again</button>
            </div>

        </div>

    </div>

    <script>
        // Quiz Data - Questions, options, and correct answers
        const quizData = {
            verbal: [
                {
                    question: "Choose the word that is most similar in meaning to 'VEX'.",
                    options: ["Confuse", "Annoy", "Soothe", "Amuse"],
                    correctAnswer: 1
                },
                {
                    question: "Find the antonym for 'PLIABLE'.",
                    options: ["Flexible", "Rigid", "Ductile", "Malleable"],
                    correctAnswer: 1
                },
                {
                    question: "Read the sentence and find the error: 'He have gone to the store yesterday.'",
                    options: ["He", "have gone", "to the store", "yesterday"],
                    correctAnswer: 1
                },
                {
                    question: "Which of the following is a synonym for 'Ephemeral'?",
                    options: ["Permanent", "Fleeting", "Eternal", "Constant"],
                    correctAnswer: 1
                },
                {
                    question: "Identify the odd one out: 'Hammer, Screwdriver, Wrench, Nail'.",
                    options: ["Hammer", "Screwdriver", "Wrench", "Nail"],
                    correctAnswer: 3
                }
            ],
            quantitative: [
                {
                    question: "If a train travels at 60 km/h, how long will it take to travel 240 km?",
                    options: ["2 hours", "3 hours", "4 hours", "5 hours"],
                    correctAnswer: 2
                },
                {
                    question: "What is 15% of 200?",
                    options: ["15", "20", "30", "40"],
                    correctAnswer: 2
                },
                {
                    question: "A box contains 5 red balls and 3 blue balls. What is the probability of picking a red ball?",
                    options: ["3/8", "5/8", "1/2", "1/4"],
                    correctAnswer: 1
                },
                {
                    question: "If x + 5 = 12, what is the value of x?",
                    options: ["5", "7", "12", "17"],
                    correctAnswer: 1
                },
                {
                    question: "The area of a square is 64 cm². What is the length of its side?",
                    options: ["6 cm", "8 cm", "10 cm", "12 cm"],
                    correctAnswer: 1
                }
            ],
            programming: [
                {
                    question: "What is the output of `console.log(2 + '2')` in JavaScript?",
                    options: ["4", "22", "NaN", "Error"],
                    correctAnswer: 1
                },
                {
                    question: "Which keyword is used to define a function in Python?",
                    options: ["function", "def", "func", "define"],
                    correctAnswer: 1
                },
                {
                    question: "What does HTML stand for?",
                    options: ["HyperText Markup Language", "Hyperlink and Text Markup Language", "Home Tool Markup Language", "Hyper Tool Multi Language"],
                    correctAnswer: 0
                },
                {
                    question: "Which of the following is not a primitive data type in Java?",
                    options: ["int", "boolean", "String", "char"],
                    correctAnswer: 2
                },
                {
                    question: "What is the purpose of a 'for' loop?",
                    options: ["To execute code once", "To execute code only if a condition is true", "To execute a block of code a specified number of times", "To execute code indefinitely"],
                    correctAnswer: 2
                }
            ],
            analytical: [
                {
                    question: "If a = 5, b = 10, and c = 15, what is the value of (a + b) * c?",
                    options: ["25", "75", "150", "225"],
                    correctAnswer: 3
                },
                {
                    question: "Find the missing number in the sequence: 2, 5, 9, 14, ?",
                    options: ["18", "20", "22", "25"],
                    correctAnswer: 1
                },
                {
                    question: "A is the father of B. C is the son of A. D is the brother of B. E is the mother of D. What is the relationship between E and C?",
                    options: ["Mother", "Sister", "Wife", "Aunt"],
                    correctAnswer: 2
                },
                {
                    question: "If 'CAB' is coded as 'X' and 'DEAF' is coded as 'B', what is 'EAT' coded as?",
                    options: ["A", "B", "C", "D"],
                    correctAnswer: 0
                },
                {
                    question: "Complete the statement: 'As a bird is to a nest, so is a dog to a ____.'",
                    options: ["House", "Kennel", "Leash", "Bone"],
                    correctAnswer: 1
                }
            ],
            creative: [
                {
                    question: "A paperclip can be used for its intended purpose. What is the most unconventional use for it?",
                    options: ["Holding papers together", "A zipper pull", "Unlocking a door", "A tiny slingshot"],
                    correctAnswer: 2
                },
                {
                    question: "What is a creative name for a coffee shop?",
                    options: ["The Daily Grind", "Espresso Yourself", "Coffee Central", "Morning Brew"],
                    correctAnswer: 1
                },
                {
                    question: "If you could invent a new color, what would you name it?",
                    options: ["Red-blue", "Pebble", "Blurgle", "Sky-green"],
                    correctAnswer: 2
                },
                {
                    question: "A simple line. How many different objects can you draw with just one line?",
                    options: ["One", "Five", "Ten", "Unlimited"],
                    correctAnswer: 3
                },
                {
                    question: "What is a new and innovative way to learn a new language?",
                    options: ["Flashcards", "A tutor", "A virtual reality app", "Duolingo"],
                    correctAnswer: 2
                }
            ],
            communication: [
                {
                    question: "What is the most effective way to start a presentation?",
                    options: ["Jumping straight into the data", "Telling a personal story", "Asking a rhetorical question", "Stating your name and topic"],
                    correctAnswer: 1
                },
                {
                    question: "In a professional email, what is the best way to sign off?",
                    options: ["Best regards,", "Cheers,", "Later,", "See you soon,"],
                    correctAnswer: 0
                },
                {
                    question: "Which of the following is an example of non-verbal communication?",
                    options: ["Speaking loudly", "Writing a letter", "Maintaining eye contact", "Sending a text message"],
                    correctAnswer: 2
                },
                {
                    question: "What is the key to active listening?",
                    options: ["Planning your response", "Interrupting with your thoughts", "Focusing on the speaker and their message", "Nodding occasionally"],
                    correctAnswer: 2
                },
                {
                    question: "If you disagree with a colleague, what is the most appropriate way to express your opinion?",
                    options: ["Publicly announce your disagreement", "Keep your opinion to yourself", "Politely state your perspective and provide a different solution", "Tell your manager"],
                    correctAnswer: 2
                }
            ]
        };

        // DOM elements
        const categorySelection = document.getElementById('category-selection');
        const quizContent = document.getElementById('quiz-content');
        const resultScreen = document.getElementById('result-screen');
        const finalScoreSpan = document.getElementById('final-score');
        const resultMessageP = document.getElementById('result-message');
        const startQuizBtn = document.getElementById('start-quiz-btn');
        const restartQuizBtn = document.getElementById('restart-quiz-btn');

        // Quiz state variables
        let currentCategory = 'verbal';
        let currentQuestionIndex = 0;
        let score = 0;
        let selectedOption = -1;
        let quizInProgress = false;

        // Function to render the questions for the current category
        function renderQuestion() {
            // Hide result screen and ensure quiz content is visible
            resultScreen.classList.add('hidden');
            quizContent.classList.remove('hidden');

            const questions = quizData[currentCategory];
            const currentQuestion = questions[currentQuestionIndex];
            
            // Generate the HTML for the current question
            let questionHtml = `
                <div class="mb-6">
                    <p class="text-sm text-gray-500 mb-2">Question ${currentQuestionIndex + 1} of ${questions.length}</p>
                    <h2 class="text-xl font-bold text-gray-800">${currentQuestion.question}</h2>
                </div>
                <div id="options-container" class="space-y-3">
            `;
            currentQuestion.options.forEach((option, index) => {
                questionHtml += `
                    <div class="option-item" data-index="${index}">
                        <p class="flex-grow">${String.fromCharCode(65 + index)}. ${option}</p>
                    </div>
                `;
            });
            questionHtml += `
                </div>
                <div class="mt-8 text-center">
                    <button id="submit-answer-btn" class="submit-btn" disabled>Next Question</button>
                </div>
            `;
            quizContent.innerHTML = questionHtml;
            selectedOption = -1; // Reset selected option
            quizInProgress = true;

            // Add event listeners to the new options
            const optionsContainer = document.getElementById('options-container');
            const submitBtn = document.getElementById('submit-answer-btn');

            optionsContainer.addEventListener('click', (e) => {
                const optionItem = e.target.closest('.option-item');
                if (optionItem) {
                    // Remove 'selected' class from all options
                    document.querySelectorAll('.option-item').forEach(item => item.classList.remove('selected'));
                    // Add 'selected' class to the clicked option
                    optionItem.classList.add('selected');
                    selectedOption = parseInt(optionItem.dataset.index);
                    submitBtn.disabled = false; // Enable the submit button
                }
            });

            // Add event listener for the submit button
            submitBtn.addEventListener('click', () => {
                if (selectedOption !== -1) {
                    checkAnswer();
                }
            });
        }

        // Function to check the user's answer and move to the next question
        function checkAnswer() {
            const questions = quizData[currentCategory];
            const currentQuestion = questions[currentQuestionIndex];
            const optionsContainer = document.getElementById('options-container');
            const submitBtn = document.getElementById('submit-answer-btn');
            
            // Disable further clicks on options
            optionsContainer.style.pointerEvents = 'none';

            // Mark the correct and incorrect answers
            const optionItems = document.querySelectorAll('.option-item');
            optionItems.forEach((item, index) => {
                if (index === currentQuestion.correctAnswer) {
                    item.classList.add('correct');
                } else if (index === selectedOption) {
                    item.classList.add('incorrect');
                }
                item.classList.remove('selected');
            });

            // Update score if correct
            if (selectedOption === currentQuestion.correctAnswer) {
                score++;
            }

            // Prepare for the next question or result screen
            currentQuestionIndex++;
            submitBtn.textContent = currentQuestionIndex < questions.length ? 'Next Question' : 'View Results';
            submitBtn.onclick = () => {
                if (currentQuestionIndex < questions.length) {
                    renderQuestion();
                } else {
                    displayResult();
                }
            };
        }

        // Function to display the final result screen
        function displayResult() {
            quizContent.classList.add('hidden');
            resultScreen.classList.remove('hidden');

            const questions = quizData[currentCategory];
            finalScoreSpan.textContent = `${score}/${questions.length}`;
            let message = '';

            // Generate a message based on the score
            const percentage = (score / questions.length) * 100;
            if (percentage >= 80) {
                message = 'Great job! Your skills in this area are excellent.';
            } else if (percentage >= 50) {
                message = 'Good effort! You have a solid foundation, but there is room for improvement.';
            } else {
                message = 'Keep practicing! Reviewing the basics will help you improve your score.';
            }
            resultMessageP.textContent = message;
        }

        // Function to start a new quiz
        function startQuiz() {
            score = 0;
            currentQuestionIndex = 0;
            renderQuestion();
        }

        // Event listener for category tabs
        categorySelection.addEventListener('click', (e) => {
            const btn = e.target.closest('.btn-category');
            if (btn) {
                // Update active class
                document.querySelectorAll('.btn-category').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                
                // Update quiz category and reset state
                currentCategory = btn.dataset.category;
                score = 0;
                currentQuestionIndex = 0;
                quizInProgress = false;

                // Show initial screen with new title and description
                let title = '';
                let description = '';
               switch (currentCategory) {
    case 'verbal':
        title = 'Verbal Reasoning Quiz';
        description = "This section will test your ability to understand, analyze, and interpret written information. Click 'Start Quiz' when you are ready!";
        break;
    case 'quantitative':
        title = 'Quantitative Aptitude Quiz';
        description = "This section will assess your numerical and mathematical skills, including problem-solving and logical reasoning. Click 'Start Quiz' when you are ready!";
        break;
    case 'programming':
        title = 'Programming Quiz';
        description = "This section evaluates your basic programming concepts, logic, and syntax knowledge. Click 'Start Quiz' when you are ready!";
        break;
    case 'analytical':
        title = 'Analytical Skills Quiz';
        description = "This quiz assesses your ability to think logically and solve complex problems. Click 'Start Quiz' when you are ready!";
        break;
    case 'creative':
        title = 'Creative Thinking Quiz';
        description = "This quiz challenges you to think innovatively and come up with unique solutions. Click 'Start Quiz' when you are ready!";
        break;
    case 'communication':
        title = 'Communication Skills Quiz';
        description = "This section evaluates your ability to express yourself clearly and effectively. Click 'Start Quiz' when you are ready!";
        break;
}


                quizContent.innerHTML = `
                    <div id="initial-screen" class="text-center">
                        <h2 class="text-2xl font-bold text-gray-800 mb-4">${title}</h2>
                        <p class="text-gray-600 mb-6">${description}</p>
                        <button id="start-quiz-btn" class="submit-btn">Start Quiz</button>
                    </div>
                `;
                
                document.getElementById('start-quiz-btn').addEventListener('click', startQuiz);
            }
        });

        // Event listeners for quiz control buttons
        startQuizBtn.addEventListener('click', startQuiz);
        restartQuizBtn.addEventListener('click', () => {
            // Revert to initial state
            quizInProgress = false;
            quizContent.classList.remove('hidden');
            resultScreen.classList.add('hidden');
            // Re-render the initial screen for the current category
            categorySelection.querySelector(`.btn-category[data-category="${currentCategory}"]`).click();
        });

    </script>
</body>
</html>
"""
EXAMS_HTML="""
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Exams Hub</title>
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        body {
            font-family: 'Inter', sans-serif;
        }
        .bg-custom-gradient {
            background-image: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        /* .tab-btn styles are handled by Tailwind classes in HTML */
        .dark .card {
            box-shadow: 0 10px 15px -3px rgba(255,255,255,0.1), 0 4px 6px -2px rgba(255,255,255,0.05);
        }
        .dark .text-gray-800 {
            color: #e2e8f0;
        }
        .dark .text-gray-600 {
            color: #94a3b8;
        }
        .dark .text-gray-500 {
            color: #64748b;
        }
        .dark .bg-gray-100 {
            background-color: #1a202c;
        }
        .toggle-container {
            display: inline-block;
            width: 50px;
            height: 28px;
            background-color: #ccc;
            border-radius: 14px;
            position: relative;
            cursor: pointer;
            transition: background-color 0.2s;
        }
        .toggle-container.active {
            background-color: #4338ca;
        }
        .toggle-ball {
            position: absolute;
            top: 2px;
            left: 2px;
            width: 24px;
            height: 24px;
            background-color: white;
            border-radius: 50%;
            transition: transform 0.2s;
        }
        .toggle-container.active .toggle-ball {
            transform: translateX(22px);
        }
        .loader {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #4338ca;
            border-radius: 50%;
            width: 24px;
            height: 24px;
            animation: spin 1s linear infinite;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
    </style>
</head>
<body class="bg-gray-100 dark:bg-gray-900 transition-colors duration-200 min-h-screen p-8">

    <div class="max-w-7xl mx-auto">
        <!-- Header -->
        <header class="flex justify-between items-center mb-8">
            <h1 class="text-3xl font-extrabold text-gray-800 dark:text-white">Entrance Exams Hub</h1>
            <div class="flex items-center space-x-4">
                <div id="theme-toggle" class="toggle-container">
                    <div class="toggle-ball"></div>
                </div>
                <i id="theme-icon" class="fas fa-sun text-xl text-yellow-500 dark:text-gray-400"></i>
            </div>
        </header>

        <!-- Career Field Tabs -->
        <div class="flex flex-wrap border-b border-gray-200 dark:border-gray-700 mb-6">
            <button class="tab-btn active px-6 py-3 rounded-t-lg font-semibold text-gray-600 dark:text-gray-300 transition-colors duration-200 ease-in-out text-white bg-custom-gradient" data-career="engineering">Engineering</button>
            <button class="tab-btn px-6 py-3 rounded-t-lg font-semibold text-gray-600 dark:text-gray-300 transition-colors duration-200 ease-in-out" data-career="medical">Medical</button>
            <button class="tab-btn px-6 py-3 rounded-t-lg font-semibold text-gray-600 dark:text-gray-300 transition-colors duration-200 ease-in-out" data-career="law">Law</button>
            <button class="tab-btn px-6 py-3 rounded-t-lg font-semibold text-gray-600 dark:text-gray-300 transition-colors duration-200 ease-in-out" data-career="business">Business</button>
            <button class="tab-btn px-6 py-3 rounded-t-lg font-semibold text-gray-600 dark:text-gray-300 transition-colors duration-200 ease-in-out" data-career="arts">Arts</button>
            <button class="tab-btn px-6 py-3 rounded-t-lg font-semibold text-gray-600 dark:text-gray-300 transition-colors duration-200 ease-in-out" data-career="pure_science">Pure Science</button>
        </div>

        <!-- Main Content Container -->
        <div id="content-container" class="grid grid-cols-1 lg:grid-cols-3 gap-6">

            <!-- Exams and Calendar Section -->
            <div class="lg:col-span-2 space-y-6">
                <!-- Exams List Card -->
                <div class="card bg-white dark:bg-gray-800 p-6 rounded-xl shadow-lg transition-colors duration-200">
                    <div class="flex items-center mb-4">
                        <i class="fas fa-list-ol text-xl text-purple-600 mr-3"></i>
                        <h2 class="text-xl font-bold text-gray-800 dark:text-white">Major Entrance Exams</h2>
                    </div>
                    <ul id="exams-list" class="list-none space-y-3">
                        <!-- Exams will be dynamically inserted here -->
                    </ul>
                </div>

                <!-- Preparation Ideas Card -->
                <div class="card">
                    <div class="flex items-center mb-4">
                        <i class="fas fa-lightbulb text-xl text-yellow-600 mr-3"></i>
                        <h2 class="text-xl font-bold text-gray-800 dark:text-white">Preparation Ideas</h2>
                    </div>
                    <ul id="prep-ideas-list" class="list-disc list-inside space-y-2 text-gray-600 dark:text-gray-400">
                        <!-- Ideas will be dynamically inserted here -->
                    </ul>
                    <div class="mt-4 text-center">
                        <button id="generate-ideas-btn" class="text-sm font-medium text-purple-600 dark:text-purple-400 hover:underline">
                            Generate more ideas with AI
                        </button>
                        <div id="ideas-loader" class="loader mx-auto mt-2 hidden"></div>
                    </div>
                </div>
            </div>

            <!-- Calendar and Study Tools Section -->
            <div class="lg:col-span-1 space-y-6">
                <!-- Exam Calendar Card -->
                <div class="card">
                    <div class="flex items-center mb-4">
                        <i class="fas fa-calendar-alt text-xl text-green-600 mr-3"></i>
                        <h2 class="text-xl font-bold text-gray-800 dark:text-white">Exam Calendar</h2>
                    </div>
                    <div id="calendar-view" class="grid grid-cols-7 gap-1 text-center text-sm text-gray-600 dark:text-gray-400">
                        <!-- Calendar will be dynamically inserted here -->
                    </div>
                    <div id="exam-dates-list" class="mt-4 text-sm text-gray-800 dark:text-white">
                        <!-- Upcoming exam dates will be dynamically inserted here -->
                    </div>
                </div>

                <!-- Study Tools Card -->
                <div class="card">
                    <div class="flex items-center mb-4">
                        <i class="fas fa-clock text-xl text-red-600 mr-3"></i>
                        <h2 class="text-xl font-bold text-gray-800 dark:text-white">Pomodoro Timer</h2>
                    </div>
                    <div class="flex flex-col items-center">
                        <div id="timer-display" class="text-5xl font-bold text-gray-800 dark:text-white my-4">25:00</div>
                        <div class="flex space-x-4">
                            <button id="start-timer-btn" class="bg-green-500 text-white px-6 py-2 rounded-full font-bold">Start</button>
                            <button id="pause-timer-btn" class="bg-yellow-500 text-white px-6 py-2 rounded-full font-bold">Pause</button>
                            <button id="reset-timer-btn" class="bg-red-500 text-white px-6 py-2 rounded-full font-bold">Reset</button>
                        </div>
                    </div>
                </div>
            </div>

        </div>
    </div>

    <script>
        // Data for each career field
        const examsData = {
            engineering: {
                exams: [
                    { name: "JEE Main", link: "https://jeemain.nta.nic.in/" },
                    { name: "JEE Advanced", link: "https://jeeadv.ac.in/" },
                    { name: "BITSAT", link: "https://www.bitsadmission.com/" },
                    { name: "VITEEE", link: "https://viteee.vit.ac.in/" },
                    { name: "MHT CET", link: "https://cetcell.mahacet.org/" },
                ],
                dates: [
                    { month: 8, day: 15, event: "JEE Advanced Results" },
                    { month: 9, day: 10, event: "BITSAT Application Deadline" },
                ],
                prepIdeas: [
                    "Master the core concepts of Physics, Chemistry, and Mathematics.",
                    "Solve previous year's question papers to understand the exam pattern.",
                    "Take mock tests regularly to improve time management and accuracy.",
                ]
            },
            medical: {
                exams: [
                    { name: "NEET UG", link: "https://neet.nta.nic.in/" },
                    { name: "AIIMS MBBS", link: "https://www.aiimsexams.ac.in/" },
                    { name: "JIPMER", link: "https://www.jipmer.edu.in/" },
                ],
                dates: [
                    { month: 8, day: 20, event: "NEET UG Counselling begins" },
                    { month: 9, day: 5, event: "JIPMER Exam Date" },
                ],
                prepIdeas: [
                    "Focus on Biology (Botany and Zoology) as it has a high weightage.",
                    "Practice diagrams and understand the functions of various biological systems.",
                    "Solve NCERT-based questions thoroughly.",
                ]
            },
            law: {
                exams: [
                    { name: "CLAT", link: "https://consortiumofnlus.ac.in/" },
                    { name: "LSAT India", link: "https://www.lsatindia.in/" },
                    { name: "AILET", link: "https://nludelhi.ac.in/ailet.aspx" },
                ],
                dates: [
                    { month: 8, day: 25, event: "CLAT Application starts" },
                    { month: 10, day: 12, event: "LSAT India Exam" },
                ],
                prepIdeas: [
                    "Improve your reading comprehension and vocabulary.",
                    "Stay updated on current affairs and legal developments.",
                    "Practice logical reasoning and critical thinking questions.",
                ]
            },
            business: {
                exams: [
                    { name: "CAT", link: "https://iimcat.ac.in/" },
                    { name: "GMAT", link: "https://www.mba.com/exams/gmat" },
                    { name: "XAT", link: "https://xatonline.in/" },
                ],
                dates: [
                    { month: 9, day: 1, event: "CAT Registration opens" },
                    { month: 11, day: 24, event: "GMAT Exam Date" },
                ],
                prepIdeas: [
                    "Strengthen your quantitative aptitude and data interpretation skills.",
                    "Read business journals and newspapers to enhance your general knowledge.",
                    "Improve your communication and essay writing skills for the interview stage.",
                ]
            },
            arts: {
                exams: [
                    { name: "NCHM JEE", link: "https://nchmjee.nta.nic.in/" },
                    { name: "UCEED", link: "https://uceed.iitb.ac.in/" },
                    { name: "NID DAT", link: "https://admissions.nid.edu/" },
                ],
                dates: [
                    { month: 8, day: 18, event: "UCEED Application closes" },
                    { month: 10, day: 20, event: "NID DAT Exam" },
                ],
                prepIdeas: [
                    "Build a strong portfolio of your creative work.",
                    "Practice sketching and drawing skills regularly.",
                    "Develop your critical and analytical perspective on art and design.",
                ]
            },
            pure_science: {
                exams: [
                    { name: "NEST", link: "https://www.nestexam.in/" },
                    { name: "IISER Aptitude Test", link: "https://www.iiseradmission.in/" },
                    { name: "SCUET", link: "https://cuet.samarth.ac.in/" },
                ],
                dates: [
                    { month: 9, day: 8, event: "NEST Exam Date" },
                    { month: 10, day: 5, event: "IISER Aptitude Test Results" },
                ],
                prepIdeas: [
                    "Deepen your understanding of core scientific principles.",
                    "Engage in hands-on experiments and projects.",
                    "Follow recent advancements in scientific research.",
                ]
            }
        };

        const contentContainer = document.getElementById('content-container');
        const tabContainer = document.querySelector('.flex.flex-wrap');
        const examsListUl = document.getElementById('exams-list');
        const prepIdeasListUl = document.getElementById('prep-ideas-list');
        const calendarViewDiv = document.getElementById('calendar-view');
        const examDatesListDiv = document.getElementById('exam-dates-list');
        const generateIdeasBtn = document.getElementById('generate-ideas-btn');
        const ideasLoader = document.getElementById('ideas-loader');
        
        let currentCareer = 'engineering';
        let timer;
        let isTimerRunning = false;
        let totalSeconds = 25 * 60;
        const pomodoroDuration = 25 * 60; // 25 minutes in seconds

        // Function to render content for a selected career field
        function renderContent(career) {
            const data = examsData[career];
            if (!data) return;

            // Update Exams List
            examsListUl.innerHTML = data.exams.map(exam => `
                <li class="flex items-center text-gray-800 dark:text-gray-200">
                    <i class="fas fa-check-circle text-purple-500 mr-2"></i>
                    <a href="${exam.link}" target="_blank" class="hover:underline">${exam.name}</a>
                </li>
            `).join('');

            // Update Preparation Ideas
            prepIdeasListUl.innerHTML = data.prepIdeas.map(idea => `
                <li>${idea}</li>
            `).join('');

            // Update Calendar and Upcoming Dates
            renderCalendar(data.dates);
        }

        // Function to render the calendar
        function renderCalendar(dates) {
            const now = new Date();
            const year = now.getFullYear();
            const month = now.getMonth();
            const today = now.getDate();

            const daysInMonth = new Date(year, month + 1, 0).getDate();
            const firstDayOfMonth = new Date(year, month, 1).getDay(); // 0 for Sunday, 1 for Monday

            calendarViewDiv.innerHTML = `
                <div class="col-span-7 bg-gray-200 dark:bg-gray-700 py-2 rounded-t-lg font-bold text-gray-800 dark:text-white text-center mb-2">
                    ${now.toLocaleString('default', { month: 'long' })} ${year}
                </div>
                ${['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map(day => `<div class="font-bold text-gray-700 dark:text-gray-300">${day}</div>`).join('')}
            `;

            for (let i = 0; i < firstDayOfMonth; i++) {
                calendarViewDiv.innerHTML += '<div></div>';
            }

            dates.sort((a, b) => a.day - b.day);
            examDatesListDiv.innerHTML = `
                <h3 class="font-semibold text-lg mb-2">Upcoming Exam Dates</h3>
                <ul class="space-y-1">
                    ${dates.map(date => {
                        const eventDate = new Date(year, date.month - 1, date.day);
                        return `<li class="text-sm">
                            <span class="font-bold">${eventDate.toLocaleDateString()}</span>: ${date.event}
                        </li>`;
                    }).join('')}
                </ul>
            `;
            
            for (let day = 1; day <= daysInMonth; day++) {
                const isExamDay = dates.some(date => date.day === day && date.month === month + 1);
                const isToday = day === today;
                const dayClass = isExamDay ? 'bg-purple-500 text-white rounded-full' : (isToday ? 'bg-blue-200 dark:bg-blue-700 rounded-full' : '');
                calendarViewDiv.innerHTML += `<div class="p-2 aspect-square flex items-center justify-center ${dayClass}">${day}</div>`;
            }
        }

        // Pomodoro Timer Functions
        function updateTimerDisplay() {
            const minutes = String(Math.floor(totalSeconds / 60)).padStart(2, '0');
            const seconds = String(totalSeconds % 60).padStart(2, '0');
            document.getElementById('timer-display').textContent = `${minutes}:${seconds}`;
        }

        function startTimer() {
            if (isTimerRunning) return;
            isTimerRunning = true;
            timer = setInterval(() => {
                if (totalSeconds > 0) {
                    totalSeconds--;
                    updateTimerDisplay();
                } else {
                    clearInterval(timer);
                    isTimerRunning = false;
                    alert('Time to take a break!');
                }
            }, 1000);
        }

        function pauseTimer() {
            if (!isTimerRunning) return;
            clearInterval(timer);
            isTimerRunning = false;
        }

        function resetTimer() {
            clearInterval(timer);
            isTimerRunning = false;
            totalSeconds = pomodoroDuration;
            updateTimerDisplay();
        }

        // Theme toggle function
        function toggleTheme() {
            const html = document.documentElement;
            const toggle = document.getElementById('theme-toggle');
            const icon = document.getElementById('theme-icon');

            if (html.classList.contains('dark')) {
                html.classList.remove('dark');
                toggle.classList.remove('active');
                icon.classList.remove('fa-moon');
                icon.classList.add('fa-sun');
                localStorage.setItem('theme', 'light');
            } else {
                html.classList.add('dark');
                toggle.classList.add('active');
                icon.classList.remove('fa-sun');
                icon.classList.add('fa-moon');
                localStorage.setItem('theme', 'dark');
            }
        }

        // Function to generate new prep ideas with AI
        async function getAiSuggestions(careerField) {
            ideasLoader.classList.remove('hidden');
            generateIdeasBtn.disabled = true;

            const prompt = `Generate 5 detailed and specific preparation tips for a student preparing for entrance exams in the ${careerField} field. The tips should be actionable and focused on study strategies. Respond with a JSON array of strings.`;
            const chatHistory = [{ role: "user", parts: [{ text: prompt }] }];
            
            const payload = {
                contents: chatHistory,
                generationConfig: {
                    responseMimeType: "application/json",
                    responseSchema: {
                        type: "ARRAY",
                        items: {
                            type: "STRING"
                        }
                    }
                }
            };
            
            const apiKey = ""; // Canvas will provide this
            const apiUrl = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key=${apiKey}`;

            let retries = 0;
            const maxRetries = 5;
            let delay = 1000; // 1 second

            while (retries < maxRetries) {
                try {
                    const response = await fetch(apiUrl, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    });

                    const result = await response.json();
                    
                    if (response.ok) {
                        const jsonString = result.candidates[0].content.parts[0].text;
                        const newIdeas = JSON.parse(jsonString);
                        
                        prepIdeasListUl.innerHTML = newIdeas.map(idea => `
                            <li>${idea}</li>
                        `).join('');

                        ideasLoader.classList.add('hidden');
                        generateIdeasBtn.disabled = false;
                        return;
                    } else if (response.status === 429) {
                        // Handle rate limiting with exponential backoff
                        retries++;
                        await new Promise(resolve => setTimeout(resolve, delay));
                        delay *= 2; // Exponential backoff
                        continue;
                    } else {
                        throw new Error(`API error: ${response.statusText}`);
                    }

                } catch (error) {
                    console.error('Error fetching AI suggestions:', error);
                    prepIdeasListUl.innerHTML = `<li class="text-red-500">Failed to load new ideas. Please try again later.</li>`;
                    ideasLoader.classList.add('hidden');
                    generateIdeasBtn.disabled = false;
                    return;
                }
            }
        }


        // Event Listeners
        tabContainer.addEventListener('click', (e) => {
            const btn = e.target.closest('.tab-btn');
            if (btn) {
                document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                currentCareer = btn.dataset.career;
                renderContent(currentCareer);
            }
        });

        document.getElementById('theme-toggle').addEventListener('click', toggleTheme);
        generateIdeasBtn.addEventListener('click', () => getAiSuggestions(currentCareer));
        document.getElementById('start-timer-btn').addEventListener('click', startTimer);
        document.getElementById('pause-timer-btn').addEventListener('click', pauseTimer);
        document.getElementById('reset-timer-btn').addEventListener('click', resetTimer);

        // Initial setup on page load
        window.onload = function() {
            // Apply saved theme preference
            if (localStorage.getItem('theme') === 'dark') {
                document.documentElement.classList.add('dark');
                document.getElementById('theme-toggle').classList.add('active');
                document.getElementById('theme-icon').classList.remove('fa-sun');
                document.getElementById('theme-icon').classList.add('fa-moon');
            }
            renderContent(currentCareer);
            updateTimerDisplay();
        };
    </script>
</body>
</html>

"""
PROGRESS_TRACKING_HTML="""
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Progress Tracking</title>
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <!-- Chart.js for advanced analytics graphs -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        body {
            font-family: 'Inter', sans-serif;
            transition: background-color 0.3s, color 0.3s;
        }
        /* Header gradient (adjusted for a wider layout) */
        .bg-gradient-header {
            background: linear-gradient(135deg, #f7d1d1 0%, #a78bfa 100%);
        }
        .card {
            background-color: #ffffff;
            border-radius: 16px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
            padding: 24px;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 8px 20px rgba(0, 0, 0, 0.15);
        }
        .progress-bar {
            width: 100%;
            background-color: #e5e7eb;
            border-radius: 9999px;
            height: 10px;
            overflow: hidden;
        }
        .progress-fill {
            height: 100%;
            background-image: linear-gradient(90deg, #a78bfa 0%, #8b5cf6 100%);
            border-radius: 9999px;
            transition: width 0.5s ease-in-out;
        }
        .chip {
            display: inline-flex;
            align-items: center;
            padding: 6px 12px;
            border-radius: 9999px;
            font-size: 0.875rem;
            font-weight: 500;
            margin-right: 8px;
            margin-bottom: 8px;
            color: #4b5563;
            background-color: #e5e7eb;
        }
        .chip.gold { background-color: #fcd34d; color: #78350f; }
        .chip.pink { background-color: #fbcfe8; color: #831843; }
        .chip.teal { background-color: #99f6e4; color: #064e3b; }
        .chip.blue { background-color: #bfdbfe; color: #1e40af; } /* new blue chip */

        /* Theme toggle styles */
        .toggle-container {
            display: inline-block;
            width: 50px;
            height: 28px;
            background-color: #ccc;
            border-radius: 14px;
            position: relative;
            cursor: pointer;
            transition: background-color 0.2s;
        }
        .toggle-container.active {
            background-color: #4338ca;
        }
        .toggle-ball {
            position: absolute;
            top: 2px;
            left: 2px;
            width: 24px;
            height: 24px;
            background-color: white;
            border-radius: 50%;
            transition: transform 0.2s;
        }
        .toggle-container.active .toggle-ball {
            transform: translateX(22px);
        }

        /* Dark mode overrides */
        html.dark body {
            background-color: #1a202c;
            color: #e2e8f0;
        }
        html.dark .card {
            background-color: #2d3748;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
        }
        html.dark .text-gray-800 {
            color: #e2e8f0;
        }
        html.dark .text-gray-500 {
            color: #a0aec0;
        }
        html.dark .progress-bar {
            background-color: #4a5568;
        }
        html.dark .chip {
            background-color: #4a5568;
            color: #e2e8f0;
        }
    </style>
</head>
<body class="bg-gray-100 dark:bg-gray-900 text-gray-800 dark:text-gray-200 transition-colors duration-200">

    <div class="max-w-7xl mx-auto min-h-screen flex flex-col p-6">
        <!-- Header Section -->
        <div class="w-full bg-gradient-header rounded-t-3xl p-6 text-white text-center shadow-lg">
            <div class="flex justify-between items-center mb-4">
                <!-- Empty div for alignment on left -->
                <div></div> 
                <h1 class="text-3xl font-extrabold flex-grow">
                    <i class="fas fa-medal mr-2"></i>Progress Tracking
                </h1>
                <div class="flex items-center">
                    <div id="theme-toggle" class="toggle-container">
                        <div class="toggle-ball"></div>
                    </div>
                    <i id="theme-icon" class="fas fa-sun text-xl ml-2"></i>
                </div>
            </div>
            <p class="text-gray-100">Your Learning Journey</p>
        </div>

        <!-- Main Content Area -->
        <div class="w-full bg-gray-50 dark:bg-gray-800 rounded-b-3xl p-8 space-y-6 shadow-lg transform -translate-y-4 flex-grow">

            <!-- Summary View -->
            <div id="summary-view">
                <h2 class="text-2xl font-bold mb-6 text-purple-700 dark:text-purple-400">Quick Overview</h2>
                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    <!-- Overall Progress Card -->
                    <div class="card">
                        <div class="flex items-center mb-4">
                            <i class="fas fa-tasks text-2xl text-purple-600 mr-3"></i>
                            <h3 class="text-xl font-semibold">Overall Progress</h3>
                        </div>
                        <p class="text-gray-600 dark:text-gray-400 mb-2" id="overall-progress-text">Career Exploration: <span class="font-bold text-green-500">Completed</span></p>
                        <div class="progress-bar">
                            <div class="progress-fill" id="overall-progress-fill" style="width: 75%;"></div>
                        </div>
                    </div>

                    <!-- Time Spent Card -->
                    <div class="card">
                        <div class="flex items-center mb-4">
                            <i class="fas fa-clock text-2xl text-blue-600 mr-3"></i>
                            <h3 class="text-xl font-semibold">Time Spent</h3>
                        </div>
                        <div class="flex justify-around text-center mt-4">
                            <div>
                                <p class="text-3xl font-bold text-blue-700 dark:text-blue-400" id="session-time">0m 0s</p>
                                <p class="text-gray-500 text-sm">This Session</p>
                            </div>
                            <div>
                                <p class="text-3xl font-bold text-red-700 dark:text-red-400" id="total-time">0h 0m</p>
                                <p class="text-gray-500 text-sm">Total App Usage</p>
                            </div>
                        </div>
                    </div>

                    <!-- Achievements Card -->
                    <div class="card">
                        <div class="flex items-center mb-4">
                            <i class="fas fa-trophy text-2xl text-yellow-600 mr-3"></i>
                            <h3 class="text-xl font-semibold">Achievements</h3>
                        </div>
                        <div id="achievements-container" class="flex flex-wrap gap-2 mt-4">
                            <span class="chip gold"><i class="fas fa-award mr-2"></i>First Assessment</span>
                            <span class="chip pink"><i class="fas fa-check-circle mr-2"></i>Profile Complete</span>
                            <span class="chip teal"><i class="fas fa-rocket mr-2"></i>Career Explorer</span>
                        </div>
                    </div>
                </div>
                <!-- Button to toggle to Advanced Analytics -->
                <div class="text-center mt-8">
                    <button id="toggle-advanced-btn" class="bg-purple-600 hover:bg-purple-700 text-white font-bold py-3 px-8 rounded-full shadow-lg transition-all duration-300">
                        Detailed Analytics
                    </button>
                </div>
            </div>

            <!-- Advanced Analytics View (Initially hidden) -->
            <div id="advanced-view" class="hidden">
                <h2 class="text-2xl font-bold mb-6 text-purple-700 dark:text-purple-400">Advanced Analytics</h2>
                <button id="back-to-summary-btn" class="bg-gray-300 hover:bg-gray-400 text-gray-800 font-bold py-2 px-6 rounded-full shadow-md transition-all duration-300 mb-6">
                    <i class="fas fa-arrow-left mr-2"></i>Back to Summary
                </button>
                
                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <!-- Performance Trend Chart Card -->
                    <div class="card">
                        <h3 class="text-xl font-semibold mb-4 text-gray-800 dark:text-white">Performance Trend Over Time</h3>
                        <canvas id="performanceChart"></canvas>
                    </div>

                    <!-- Skill Proficiency Chart Card -->
                    <div class="card">
                        <h3 class="text-xl font-semibold mb-4 text-gray-800 dark:text-white">Skill Proficiency Breakdown</h3>
                        <canvas id="skillChart"></canvas>
                    </div>

                    <!-- Activity Log Card -->
                    <div class="card lg:col-span-2">
                        <h3 class="text-xl font-semibold mb-4 text-gray-800 dark:text-white">Recent Activity Log</h3>
                        <ul class="list-disc list-inside space-y-2 text-gray-600 dark:text-gray-400" id="activity-log">
                            <li>Completed "Introduction to Python" module - 2 hours ago</li>
                            <li>Uploaded 12th Grade Marksheet - Yesterday</li>
                            <li>Explored "Engineering" career path - 3 days ago</li>
                            <li>Attempted "Quantitative Aptitude" quiz - 5 days ago</li>
                        </ul>
                    </div>
                </div>
            </div>

        </div>
    </div>

    <script>
        document.addEventListener('DOMContentLoaded', function() {
            // --- DOM Elements ---
            const themeToggle = document.getElementById('theme-toggle');
            const htmlTag = document.documentElement;
            const themeIcon = document.getElementById('theme-icon');
            const overallProgressText = document.getElementById('overall-progress-text');
            const overallProgressFill = document.getElementById('overall-progress-fill');
            const sessionTimeDisplay = document.getElementById('session-time');
            const totalTimeDisplay = document.getElementById('total-time');
            const achievementsContainer = document.getElementById('achievements-container');
            const summaryView = document.getElementById('summary-view');
            const advancedView = document.getElementById('advanced-view');
            const toggleAdvancedBtn = document.getElementById('toggle-advanced-btn');
            const backToSummaryBtn = document.getElementById('back-to-summary-btn');

            let performanceChartInstance, skillChartInstance;

            // --- Theme Switching Logic ---
            function getTheme() {
                if (localStorage.getItem('theme') === 'dark' || (!('theme' in localStorage) && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
                    return 'dark';
                }
                return 'light';
            }

            function setTheme(theme) {
                if (theme === 'dark') {
                    htmlTag.classList.add('dark');
                    themeToggle.classList.add('active');
                    themeIcon.classList.remove('fa-sun');
                    themeIcon.classList.add('fa-moon');
                    localStorage.setItem('theme', 'dark');
                } else {
                    htmlTag.classList.remove('dark');
                    themeToggle.classList.remove('active');
                    themeIcon.classList.remove('fa-moon');
                    themeIcon.classList.add('fa-sun');
                    localStorage.setItem('theme', 'light');
                }
                // Re-render charts if they exist to update colors
                if (performanceChartInstance) performanceChartInstance.destroy();
                if (skillChartInstance) skillChartInstance.destroy();
                if (!advancedView.classList.contains('hidden')) {
                    renderAdvancedCharts();
                }
            }

            // Apply theme on load
            setTheme(getTheme());

            // Toggle theme on button click
            themeToggle.addEventListener('click', () => {
                const currentTheme = getTheme();
                setTheme(currentTheme === 'dark' ? 'light' : 'dark');
            });

            // --- Dynamic Time Tracking ---
            let sessionStartTime = Date.now();
            let totalAppUsageSeconds = parseFloat(localStorage.getItem('totalAppUsageSeconds')) || 0;
            let sessionInterval;

            function formatTime(seconds) {
                const h = Math.floor(seconds / 3600);
                const m = Math.floor((seconds % 3600) / 60);
                const s = Math.floor(seconds % 60);
                let formatted = '';
                if (h > 0) formatted += `${h}h `;
                formatted += `${m}m `;
                formatted += `${s}s`;

                return formatted.trim();
            }

            function updateTimeDisplays() {
                const currentSessionSeconds = Math.floor((Date.now() - sessionStartTime) / 1000);
                sessionTimeDisplay.textContent = formatTime(currentSessionSeconds);
                totalTimeDisplay.textContent = formatTime(totalAppUsageSeconds + currentSessionSeconds);
            }

            // Start session timer when page loads
            sessionInterval = setInterval(updateTimeDisplays, 1000);

            // Save total time when leaving the page
            window.addEventListener('beforeunload', () => {
                const currentSessionSeconds = Math.floor((Date.now() - sessionStartTime) / 1000);
                totalAppUsageSeconds += currentSessionSeconds;
                localStorage.setItem('totalAppUsageSeconds', totalAppUsageSeconds);
                clearInterval(sessionInterval);
            });

            // --- Achievements Simulation ---
            // Example of dynamically adding an achievement
            setTimeout(() => {
                const newAchievement = document.createElement('span');
                newAchievement.classList.add('chip', 'blue');
                newAchievement.innerHTML = `<i class="fas fa-flask mr-2"></i>Lab Explorer`;

                achievementsContainer.appendChild(newAchievement);
            }, 5000); // Add new achievement after 5 seconds

            // --- Advanced Analytics Charts ---
            function renderAdvancedCharts() {
                const isDarkMode = htmlTag.classList.contains('dark');
                const textColor = isDarkMode ? '#e2e8f0' : '#4a5568';
                const gridColor = isDarkMode ? '#4a5568' : '#cbd5e0';

                // Performance Chart
                const performanceCtx = document.getElementById('performanceChart').getContext('2d');
                performanceChartInstance = new Chart(performanceCtx, {
                    type: 'line',
                    data: {
                        labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                        datasets: [{
                            label: 'Overall Score (%)',
                            data: [75, 78, 82, 85, 88, 90],
                            borderColor: isDarkMode ? '#a78bfa' : '#8b5cf6',
                            backgroundColor: isDarkMode ? 'rgba(167, 139, 250, 0.2)' : 'rgba(139, 92, 246, 0.2)',
                            fill: true,
                            tension: 0.3
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                labels: {
                                    color: textColor
                                }
                            }
                        },
                        scales: {
                            x: {
                                ticks: { color: textColor },
                                grid: { color: gridColor }
                            },
                            y: {
                                beginAtZero: true,
                                max: 100,
                                ticks: { color: textColor },
                                grid: { color: gridColor }
                            }
                        }
                    }
                });

                // Skill Chart
                const skillCtx = document.getElementById('skillChart').getContext('2d');
                skillChartInstance = new Chart(skillCtx, {
                    type: 'radar',
                    data: {
                        labels: ['Problem Solving', 'Communication', 'Critical Thinking', 'Creativity', 'Technical Skills'],
                        datasets: [{
                            label: 'Your Proficiency',
                            data: [85, 70, 90, 75, 80], // Scores out of 100
                            backgroundColor: isDarkMode ? 'rgba(239, 68, 68, 0.3)' : 'rgba(239, 68, 68, 0.5)',
                            borderColor: isDarkMode ? '#ef4444' : '#dc2626',
                            borderWidth: 2,
                            pointBackgroundColor: isDarkMode ? '#ef4444' : '#dc2626',
                            pointBorderColor: '#fff',
                            pointHoverBackgroundColor: '#fff',
                            pointHoverBorderColor: isDarkMode ? '#ef4444' : '#dc2626'
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                labels: {
                                    color: textColor
                                }
                            }
                        },
                        scales: {
                            r: {
                                angleLines: { color: gridColor },
                                grid: { color: gridColor },
                                pointLabels: { color: textColor },
                                ticks: {
                                    backdropColor: isDarkMode ? '#2d3748' : '#ffffff', // Background for tick labels
                                    color: textColor,
                                    beginAtZero: true,
                                    max: 100,
                                    stepSize: 25 // Adjust tick intervals
                                }
                            }
                        }
                    }
                });
            }

            // --- View Toggle Logic ---
            toggleAdvancedBtn.addEventListener('click', () => {
                summaryView.classList.add('hidden');
                advancedView.classList.remove('hidden');
                renderAdvancedCharts(); // Render charts when advanced view is shown
            });

            backToSummaryBtn.addEventListener('click', () => {
                advancedView.classList.add('hidden');
                summaryView.classList.remove('hidden');
                // Destroy charts to free up resources when not in view
                if (performanceChartInstance) performanceChartInstance.destroy();
                if (skillChartInstance) skillChartInstance.destroy();
            });
        });
    </script>
</body>
</html>
"""
FEEDBACK_HTML="""
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Feedback & Support</title>
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">

    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        body {
            font-family: 'Inter', sans-serif;
            transition: background-color 0.3s, color 0.3s;
        }
        .bg-gradient-header {
            background: linear-gradient(135deg, #a78bfa 0%, #d8b4fe 100%);
        }
        .card {
            background-color: #ffffff;
            border-radius: 16px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
            padding: 24px;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .card:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 20px rgba(0, 0, 0, 0.1);
        }
        .star-rating .fa-star {
            color: #d1d5db; /* Default gray for unselected stars */
            cursor: pointer;
            transition: color 0.2s;
        }
        .star-rating .fa-star.selected {
            color: #fcd34d; /* Gold for selected stars */
        }
        textarea {
            resize: vertical;
        }
        .submit-btn {
            background-image: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 10px 24px;
            border-radius: 9999px;
            font-weight: 600;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(118, 75, 162, 0.4);
        }
        .submit-btn:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(118, 75, 162, 0.6);
        }
        .submit-btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }
        .contact-btn {
            background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
            color: white;
            padding: 10px 24px;
            border-radius: 9999px;
            font-weight: 600;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(67, 233, 123, 0.4);
        }
        .contact-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(67, 233, 123, 0.6);
        }
        
        /* Theme toggle styles */
        .toggle-container {
            display: inline-block;
            width: 50px;
            height: 28px;
            background-color: #ccc;
            border-radius: 14px;
            position: relative;
            cursor: pointer;
            transition: background-color 0.2s;
        }
        .toggle-container.active {
            background-color: #4338ca;
        }
        .toggle-ball {
            position: absolute;
            top: 2px;
            left: 2px;
            width: 24px;
            height: 24px;
            background-color: white;
            border-radius: 50%;
            transition: transform 0.2s;
        }
        .toggle-container.active .toggle-ball {
            transform: translateX(22px);
        }

        /* Dark mode overrides */
        html.dark body {
            background-color: #1a202c;
            color: #e2e8f0;
        }
        html.dark .card {
            background-color: #2d3748;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
        }
        html.dark .text-gray-800 {
            color: #e2e8f0 !important;
        }
        html.dark .text-gray-500 {
            color: #a0aec0 !important;
        }
        html.dark .text-gray-600 {
            color: #cbd5e0 !important;
        }
        html.dark .text-gray-700 {
            color: #e2e8f0 !important;
        }
        html.dark .star-rating .fa-star {
            color: #4a5568;
        }
        html.dark .star-rating .fa-star.selected {
            color: #fcd34d;
        }
        html.dark textarea, html.dark input {
            background-color: #4a5568;
            color: #e2e8f0;
            border-color: #64748b;
        }
        html.dark .feedback-item {
            background-color: #4a5568;
            border-color: #64748b;
        }
        
        .custom-scrollbar {
            scrollbar-width: thin;
            scrollbar-color: #a0aec0 #2d3748;
        }
        
        .custom-scrollbar::-webkit-scrollbar {
            width: 6px;
        }
        
        .custom-scrollbar::-webkit-scrollbar-track {
            background: #f1f1f1;
        }
        
        .custom-scrollbar::-webkit-scrollbar-thumb {
            background: #a0aec0;
            border-radius: 3px;
        }
        
        html.dark .custom-scrollbar::-webkit-scrollbar-track {
            background: #2d3748;
        }
        
        html.dark .custom-scrollbar::-webkit-scrollbar-thumb {
            background: #4a5568;
        }
    </style>
</head>
<body class="bg-gray-100 dark:bg-gray-900 text-gray-800 dark:text-gray-200 transition-colors duration-200">

    <div class="max-w-7xl mx-auto min-h-screen flex flex-col p-6">
        <!-- Header Section -->
        <div class="w-full bg-gradient-header rounded-t-3xl p-6 text-white text-center shadow-lg">
            <div class="flex justify-between items-center mb-4">
                <div></div> <!-- Empty div for alignment -->
                <h1 class="text-3xl font-extrabold flex-grow">
                    <i class="fas fa-comments mr-2"></i>Feedback & Support
                </h1>
                <div class="flex items-center">
                    <div id="theme-toggle" class="toggle-container">
                        <div class="toggle-ball"></div>
                    </div>
                    <i id="theme-icon" class="fas fa-sun text-xl ml-2"></i>
                </div>
            </div>
            <p class="text-gray-100">Share your thoughts and get assistance.</p>
            <p id="user-id-display" class="text-sm text-gray-200 mt-2">Session ID: Ready to submit feedback</p>
        </div>

        <!-- Main Content Area -->
        <div class="w-full bg-gray-50 dark:bg-gray-800 rounded-b-3xl p-8 space-y-8 shadow-lg transform -translate-y-4 flex-grow">

            <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
                <!-- Share Your Experience Column -->
                <div class="space-y-6">
                    <!-- Rate Your Experience Card -->
                    <div class="card">
                        <div class="flex items-center mb-4">
                            <i class="fas fa-star text-2xl text-yellow-500 mr-3"></i>
                            <h2 class="text-xl font-semibold">Rate Your Experience</h2>
                        </div>
                        <div id="star-rating" class="star-rating text-3xl">
                            <i class="far fa-star" data-rating="1"></i>
                            <i class="far fa-star" data-rating="2"></i>
                            <i class="far fa-star" data-rating="3"></i>
                            <i class="far fa-star" data-rating="4"></i>
                            <i class="far fa-star" data-rating="5"></i>
                        </div>
                        <p class="text-gray-600 dark:text-gray-400 text-sm mt-2" id="rating-message">Click on stars to rate.</p>
                    </div>

                    <!-- Write Feedback Card -->
                    <div class="card">
                        <div class="flex items-center mb-4">
                            <i class="fas fa-comment-dots text-2xl text-purple-600 mr-3"></i>
                            <h2 class="text-xl font-semibold">Write Feedback</h2>
                        </div>
                        <textarea id="feedback-text" rows="4" class="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-purple-500 focus:border-purple-500 bg-gray-100 dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 transition-colors duration-200" placeholder="Share your thoughts about the app..."></textarea>
                        <p id="feedback-status" class="text-sm text-gray-500 dark:text-gray-400 mt-2">Ready to submit feedback</p>
                        <div class="flex justify-end mt-4">
                            <button id="submit-feedback-btn" class="submit-btn" disabled>Submit Feedback</button>
                        </div>

                        <div class="mt-8">
                            <h3 class="text-lg font-semibold text-gray-800 dark:text-white mb-3">Recent Feedback:</h3>
                            <div id="user-feedback-list" class="space-y-3 custom-scrollbar overflow-y-auto max-h-64">
                                <p class="text-gray-500 dark:text-gray-400">No feedback submitted yet.</p>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Contact & FAQ Column -->
                <div class="space-y-6">
                    <!-- Contact Support Card -->
                    <div class="card">
                        <div class="flex items-center mb-4">
                            <i class="fas fa-phone-alt text-2xl text-blue-600 mr-3"></i>
                            <h2 class="text-xl font-semibold">Contact Support</h2>
                        </div>
                        <ul class="space-y-2 text-gray-600 dark:text-gray-400">
                            <li class="flex items-center"><i class="fas fa-envelope mr-2 text-blue-500"></i><span>Email: support@eduadvisor.com</span></li>
                            <li class="flex items-center"><i class="fas fa-mobile-alt mr-2 text-blue-500"></i><span>Phone: +91 98765 43210</span></li>
                            <li class="flex items-center"><i class="fas fa-comments mr-2 text-blue-500"></i><span>Live Chat Available 24/7</span></li>
                        </ul>
                        <div class="text-center mt-6">
                            <button id="chat-now-btn" class="contact-btn">Chat Now</button>
                        </div>
                    </div>

                    <!-- FAQ Card -->
                    <div class="card">
                        <div class="flex items-center mb-4">
                            <i class="fas fa-question-circle text-2xl text-teal-600 mr-3"></i>
                            <h2 class="text-xl font-semibold">Frequently Asked Questions</h2>
                        </div>
                        <ul class="space-y-3 text-gray-600 dark:text-gray-400">
                            <li>
                                <h4 class="font-medium text-gray-800 dark:text-white">Q: How to upload marksheets?</h4>
                                <p class="text-sm ml-2">A: Navigate to 'Academic Profile' and use the upload section for 10th/12th grade marksheets.</p>
                            </li>
                            <li>
                                <h4 class="font-medium text-gray-800 dark:text-white">Q: Is career recommendation accurate?</h4>
                                <p class="text-sm ml-2">A: Our AI uses a blend of your academic performance, interests, and industry trends for highly personalized suggestions.</p>
                            </li>
                            <li>
                                <h4 class="font-medium text-gray-800 dark:text-white">Q: Where can I find exam preparation resources?</h4>
                                <p class="text-sm ml-2">A: Check the 'Entrance Exams' section for exam-specific preparation ideas and links to resources.</p>
                            </li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        // In-memory storage for feedback
        let feedbackData = [];
        let currentRating = 0;
        let sessionId = 'user_' + Math.random().toString(36).substr(2, 9);

        // --- DOM Elements ---
        const themeToggle = document.getElementById('theme-toggle');
        const htmlTag = document.documentElement;
        const themeIcon = document.getElementById('theme-icon');
        const feedbackTextarea = document.getElementById('feedback-text');
        const submitFeedbackBtn = document.getElementById('submit-feedback-btn');
        const feedbackStatus = document.getElementById('feedback-status');
        const userIdDisplay = document.getElementById('user-id-display');
        const userFeedbackList = document.getElementById('user-feedback-list');
        const starRatingContainer = document.getElementById('star-rating');
        const ratingMessage = document.getElementById('rating-message');
        const chatNowBtn = document.getElementById('chat-now-btn');

        // Update session display
        userIdDisplay.textContent = `Session ID: ${sessionId}`;


        // --- Theme Switching Logic ---
        function getTheme() {
            if (localStorage.getItem('theme') === 'dark' || (!('theme' in localStorage) && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
                return 'dark';
            }
            return 'light';
        }

        function setTheme(theme) {
            if (theme === 'dark') {
                htmlTag.classList.add('dark');
                themeToggle.classList.add('active');
                themeIcon.classList.remove('fa-sun');
                themeIcon.classList.add('fa-moon');
                localStorage.setItem('theme', 'dark');
            } else {
                htmlTag.classList.remove('dark');
                themeToggle.classList.remove('active');
                themeIcon.classList.remove('fa-moon');
                themeIcon.classList.add('fa-sun');
                localStorage.setItem('theme', 'light');
            }
        }

        // Apply theme on load
        setTheme(getTheme());

        // Toggle theme on button click
        themeToggle.addEventListener('click', () => {
            const currentTheme = getTheme();
            setTheme(currentTheme === 'dark' ? 'light' : 'dark');
        });

        // --- Star Rating Logic ---
        function updateStarRating(rating) {
            const stars = starRatingContainer.querySelectorAll('.fa-star');
            stars.forEach((star, index) => {
                if (index < rating) {
                    star.classList.remove('far');
                    star.classList.add('fas', 'selected');
                } else {
                    star.classList.remove('fas', 'selected');
                    star.classList.add('far');
                }
            });
            currentRating = rating;
            if (rating > 0) {
                ratingStars = `<span class="ml-2">${ratingStars}</span>`;

                ratingMessage.style.color = '#10b981'; // Green color
            } else {
                ratingMessage.textContent = 'Click on stars to rate.';
                ratingMessage.style.color = ''; // Reset to default
            }
        }

        starRatingContainer.addEventListener('click', (e) => {
            const clickedStar = e.target.closest('.fa-star');
            if (clickedStar) {
                const rating = parseInt(clickedStar.dataset.rating);
                updateStarRating(rating);
                // Enable submit button if there's text and rating
                checkSubmitButtonState();
            }
        });

        // --- Feedback Submission Logic ---
        // --- Feedback Submission Logic ---
function checkSubmitButtonState() {
    const hasText = feedbackTextarea.value.trim() !== '';
    submitFeedbackBtn.disabled = !hasText;
}

feedbackTextarea.addEventListener('input', checkSubmitButtonState);

submitFeedbackBtn.addEventListener('click', () => {
    const feedbackContent = feedbackTextarea.value.trim();
    
    if (feedbackContent === '') {
        feedbackStatus.textContent = 'Feedback cannot be empty!';
        feedbackStatus.style.color = '#ef4444'; // Red
        return;
    }

    // Disable button during submission
    submitFeedbackBtn.disabled = true;
    feedbackStatus.textContent = 'Submitting feedback...';
    feedbackStatus.style.color = '#f59e0b'; // Amber

    // Submit to database via API
    fetch('/api/submit_feedback', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            feedback: feedbackContent,
            rating: currentRating
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            feedbackStatus.textContent = data.message;
            feedbackStatus.style.color = '#10b981'; // Green
            
            // Clear form
            feedbackTextarea.value = '';
            currentRating = 0;
            updateStarRating(0);
            
            // Refresh feedback list
            loadUserFeedback();
        } else {
            feedbackStatus.textContent = data.message || 'Failed to submit feedback';
            feedbackStatus.style.color = '#ef4444'; // Red
        }
    })
    .catch(error => {
        feedbackStatus.textContent = 'Network error occurred';
        feedbackStatus.style.color = '#ef4444'; // Red
    })
    .finally(() => {
        submitFeedbackBtn.disabled = false;
        checkSubmitButtonState();
        
        // Reset status message after 3 seconds
        setTimeout(() => {
            feedbackStatus.textContent = 'Ready to submit feedback';
            feedbackStatus.style.color = '';
        }, 3000);
    });
});

// --- Load User Feedback from Database ---
function loadUserFeedback() {
    fetch('/api/get_user_feedback')
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            displayFeedback(data.feedback);
        }
    })
    .catch(error => {
        console.error('Error loading feedback:', error);
    });
}

// --- Display Feedback (Modified) ---
function displayFeedback(feedbackList = []) {
    userFeedbackList.innerHTML = '';

    if (feedbackList.length === 0) {
        userFeedbackList.innerHTML = '<p class="text-gray-500 dark:text-gray-400">No feedback submitted yet.</p>';
        return;
    }

    feedbackList.forEach((data) => {
        const feedbackItem = document.createElement('div');
        feedbackItem.classList.add('feedback-item', 'p-3', 'rounded-md', 'border', 'border-gray-200', 'dark:border-gray-600', 'bg-gray-100', 'dark:bg-gray-700', 'text-gray-700', 'dark:text-gray-300');
        
        const date = new Date(data.timestamp).toLocaleString();
        
        let ratingStars = '';
        if (data.rating && data.rating > 0) {
            for (let i = 0; i < data.rating; i++) {
                ratingStars += '<i class="fas fa-star text-yellow-400 text-sm"></i>';
            }
            ratingStars = `<span class="ml-2">${ratingStars}</span>`;
        }
        
        feedbackItem.innerHTML = `
            <div class="flex justify-between items-start">
                <div class="flex-1">
                    <p class="text-sm font-semibold mb-1">${data.feedback}</p>
                    <p class="text-xs text-gray-500 dark:text-gray-400">
                        Submitted${ratingStars} on ${date}
                    </p>
                </div>
                <div class="flex space-x-2 ml-2">
                    <button class="delete-btn text-red-500 hover:text-red-700 text-xs" data-id="${data.id}">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        `;
        userFeedbackList.appendChild(feedbackItem);
    });

    // Add event listeners for delete buttons
    document.querySelectorAll('.delete-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const feedbackId = parseInt(e.target.closest('.delete-btn').dataset.id);
            deleteFeedbackFromDB(feedbackId);
        });
    });
}
        // --- Edit Feedback ---
        function editFeedback(feedbackId) {
            const feedback = feedbackData.find(item => item.id === feedbackId);
            if (feedback) {
                // Fill the form with existing data
                feedbackTextarea.value = feedback.feedback;
                currentRating = feedback.rating;
                updateStarRating(currentRating);
                checkSubmitButtonState();
                
                // Remove the original feedback from array
                feedbackData = feedbackData.filter(item => item.id !== feedbackId);
                displayFeedback();
                
                // Update status
                feedbackStatus.textContent = 'Editing feedback - make changes and submit';
                feedbackStatus.style.color = '#f59e0b'; // Amber
            }
        }

        // --- Delete Feedback ---
        function deleteFeedbackFromDB(feedbackId) {
    if (confirm('Are you sure you want to delete this feedback?')) {
        fetch(`/api/delete_feedback/${feedbackId}`, {
            method: 'DELETE'
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                loadUserFeedback(); // Refresh the list
                feedbackStatus.textContent = 'Feedback deleted successfully';
                feedbackStatus.style.color = '#ef4444'; // Red
                
                setTimeout(() => {
                    feedbackStatus.textContent = 'Ready to submit feedback';
                    feedbackStatus.style.color = '';
                }, 2000);
            } else {
                alert('Failed to delete feedback');
            }
        })
        .catch(error => {
            alert('Network error occurred');
        });
    }
}

// Initialize - load existing feedback on page load
document.addEventListener('DOMContentLoaded', function() {
    // ... existing DOMContentLoaded code ...
    
    // ADD THIS LINE TO LOAD EXISTING FEEDBACK:
    loadUserFeedback();
    checkSubmitButtonState();
});
        // --- Chat Now Button ---
        chatNowBtn.addEventListener('click', () => {
            alert('Live chat feature would be integrated here. For now, please use the email: support@eduadvisor.com');
        });

        // Initialize
        displayFeedback();
        checkSubmitButtonState();
    </script>
</body>
</html>
"""
PROTECTED_PAGE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }} - EduAdvisor</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        @import url('https://rsms.me/inter/inter.css');
        html { font-family: 'Inter', sans-serif; }
    </style>
</head>
<body class="min-h-screen bg-gray-100 dark:bg-gray-900 flex items-center justify-center transition-all duration-300">
    <div class="w-full max-w-2xl p-8 bg-white dark:bg-gray-800 rounded-2xl shadow-xl border border-gray-200 dark:border-gray-700 text-center">
        <h1 class="text-4xl font-extrabold text-purple-600 dark:text-purple-400 mb-4">{{ title }}</h1>
        <p class="text-lg text-gray-700 dark:text-gray-300 mb-8">
            Content for the {{ title }} page will go here.
        </p>
        <a href="/dashboard" class="inline-block px-8 py-3 bg-purple-600 text-white font-bold rounded-lg shadow-lg hover:bg-purple-700 transition-colors duration-300">
            Back to Dashboard
        </a>
    </div>
</body>
</html>
"""


# --- Authentication Decorator ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session or not session['logged_in']:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Application Routes ---
@app.route('/')
def splash_screen():
    """
    Renders the splash screen HTML and redirects to login after a delay.
    """
    # Renders the HTML string directly
    return render_template_string(SPLASH_SCREEN_HTML)


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handles user login."""
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, email, password_hash FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['logged_in'] = True
            session['email'] = user['email']
            session['username'] = user['username'] # Store username in session
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password. Please try again.', 'error')
            # Stay on the login page, so render the template
            return render_template_string(LOGIN_HTML) # Changed to LOGIN_HTML

    return render_template_string(LOGIN_HTML) # Changed to LOGIN_HTML

@app.route('/signup', methods=['POST'])
def signup():
    """Handles user registration."""
    username = request.form['username']
    email = request.form['email']
    password = request.form['password']
    confirm_password = request.form['confirm_password']

    if password != confirm_password:
        flash('Passwords do not match!', 'error')
        return redirect(url_for('login'))

    if len(password) < 6:
        flash('Password must be at least 6 characters long!', 'error')
        return redirect(url_for('login'))

    password_hash = generate_password_hash(password)

    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)", (username, email, password_hash))
        conn.commit()
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))
    except sqlite3.IntegrityError:
        flash('Email address already in use. Please use a different email.', 'error')
        return redirect(url_for('login'))
    finally:
        conn.close()

@app.route('/dashboard')
@login_required
def dashboard():
    """Renders the user dashboard with dynamic content."""
    user_name = session.get('username', 'User') # Get username from session, default to 'User'
    return render_template_string(DASHBOARD_HTML, user_name=user_name)

@app.route('/academic_profile')
@login_required
def academic_profile():
    return render_template_string(ACADEMIC_PROFILE_HTML)

@app.route('/career_exploration')
def career_exploration():
   return render_template_string(CAREER_EXPLORATION_HTML)

@app.route('/skill_assessment')
@login_required
def skill_assessment():
    return render_template_string(SKILL_ASSESSMENT_HTML)

@app.route('/progress_tracking')
def progress_tracking():
    return render_template_string(PROGRESS_TRACKING_HTML)

@app.route('/exams')
def exams():
    return render_template_string(EXAMS_HTML)

@app.route('/feedback')
@login_required
def feedback():
    return render_template_string(FEEDBACK_HTML)
# ADD THESE NEW ROUTES AFTER THE EXISTING ROUTES:

@app.route('/api/submit_feedback', methods=['POST'])
@login_required
def submit_feedback():
    """API endpoint to submit feedback to database"""
    data = request.get_json()
    
    if not data or 'feedback' not in data:
        return jsonify({'success': False, 'message': 'No feedback provided'}), 400
    
    feedback_text = data['feedback'].strip()
    rating = data.get('rating', 0)
    
    if not feedback_text:
        return jsonify({'success': False, 'message': 'Feedback cannot be empty'}), 400
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get user info from session
        user_email = session.get('email')
        username = session.get('username')
        
        # Get user_id from database
        cursor.execute("SELECT id FROM users WHERE email = ?", (user_email,))
        user_row = cursor.fetchone()
        user_id = user_row['id'] if user_row else 0
        
        # Insert feedback
        cursor.execute('''
            INSERT INTO feedback (user_id, username, email, feedback_text, rating, created_at) 
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, username, user_email, feedback_text, rating, datetime.now()))
        
        conn.commit()
        feedback_id = cursor.lastrowid
        conn.close()
        
        return jsonify({
            'success': True, 
            'message': 'Feedback submitted successfully!',
            'feedback_id': feedback_id
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': 'Database error occurred'}), 500

@app.route('/api/get_user_feedback', methods=['GET'])
@login_required
def get_user_feedback():
    """API endpoint to get user's feedback from database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        user_email = session.get('email')
        
        # Get user's feedback from database
        cursor.execute('''
            SELECT id, feedback_text, rating, created_at 
            FROM feedback 
            WHERE email = ? 
            ORDER BY created_at DESC
        ''', (user_email,))
        
        feedback_rows = cursor.fetchall()
        conn.close()
        
        # Convert to list of dictionaries
        feedback_list = []
        for row in feedback_rows:
            feedback_list.append({
                'id': row['id'],
                'feedback': row['feedback_text'],
                'rating': row['rating'],
                'timestamp': row['created_at']
            })
        
        return jsonify({'success': True, 'feedback': feedback_list})
        
    except Exception as e:
        return jsonify({'success': False, 'message': 'Database error occurred'}), 500

@app.route('/api/delete_feedback/<int:feedback_id>', methods=['DELETE'])
@login_required
def delete_feedback(feedback_id):
    """API endpoint to delete user's feedback"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        user_email = session.get('email')
        
        # Delete feedback (ensure it belongs to the current user)
        cursor.execute('''
            DELETE FROM feedback 
            WHERE id = ? AND email = ?
        ''', (feedback_id, user_email))
        
        if cursor.rowcount > 0:
            conn.commit()
            conn.close()
            return jsonify({'success': True, 'message': 'Feedback deleted successfully'})
        else:
            conn.close()
            return jsonify({'success': False, 'message': 'Feedback not found'}), 404
            
    except Exception as e:
        return jsonify({'success': False, 'message': 'Database error occurred'}), 500

@app.route('/timeline')
@login_required
def timeline():
    """Timeline page - requires login"""
    return render_template_string(PROTECTED_PAGE_TEMPLATE, title="Timeline")

@app.route('/logout')
def logout():
    """Clear the session and log the user out"""
    session.clear()
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('login'))

# API endpoint for checking login status
@app.route('/api/check_login')
def check_login():
    """API endpoint to check if user is logged in"""
    return jsonify({
        'logged_in': session.get('logged_in', False),
        'username': session.get('username', '')
    })

if __name__ == '__main__':
    # Initialize database before running the app
    init_db()
    app.run(debug=True)
