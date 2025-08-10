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
                    <a href="#" class="nav-link flex items-center p-3 rounded-xl hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200" data-page="academic-profile">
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
                        <a href="{{ url_for('academic_profile') }}">📑 Academic Profile</a>
                    </div>
                `,
                'career-exploration': `
                    <div class="card">
                        <a href="{{ url_for('career_exploration') }}">🌐 Career Exploration</a>
                    </div>
                `,

                'skill-assessment': `
                    <div class="card">
                        <a href="{{ url_for('skill_assessment') }}">🛠 Skill Assessment</a>
                    </div>
                `,

                'entrance-exams': `
                    <div class="card">
                         <a href="{{ url_for('exams') }}">📝 Exams</a>
                    </div>
                `,
                'progress-tracking': `
                    <div class="bg-white dark:bg-gray-800 p-8 rounded-2xl shadow-lg border border-gray-200 dark:border-gray-700">
                        <h1 class="text-3xl font-extrabold text-purple-600 dark:text-purple-400 mb-6">Progress Tracking</h1>
                        <p class="mb-8 text-gray-500 dark:text-gray-400">Monitor your learning journey and set goals.</p>
                        <div class="space-y-6">
                            <div class="bg-gray-50 dark:bg-gray-900 p-6 rounded-xl border border-gray-100 dark:border-gray-700 shadow-md">
                                <h2 class="text-xl font-semibold mb-2">Subject-wise Performance</h2>
                                <ul class="list-disc list-inside space-y-2 text-sm text-gray-700 dark:text-gray-300">
                                    <li>Math: <span class="font-semibold text-green-500">Good</span> (Score: 85%)</li>
                                    <li>Science: <span class="font-semibold text-yellow-500">Average</span> (Score: 65%)</li>
                                    <li>English: <span class="font-semibold text-green-500">Excellent</span> (Score: 92%)</li>
                                </ul>
                            </div>
                            <div class="p-4 bg-gray-50 dark:bg-gray-900 rounded-xl border border-gray-100 dark:border-gray-700 shadow-md">
                                <h2 class="text-xl font-semibold mb-2">Upcoming Milestones</h2>
                                <ul class="list-disc list-inside space-y-2 text-sm text-gray-700 dark:text-gray-300">
                                    <li>Complete "Introduction to Python" course.</li>
                                    <li>Prepare for the upcoming science test.</li>
                                </ul>
                            </div>
                        </div>
                    </div>
                `,
                'feedback': `
                    <div class="bg-white dark:bg-gray-800 p-8 rounded-2xl shadow-lg border border-gray-200 dark:border-gray-700">
                        <h1 class="text-3xl font-extrabold text-purple-600 dark:text-purple-400 mb-6">Feedback & Support</h1>
                        <p class="mb-8 text-gray-500 dark:text-gray-400">Share your thoughts or get help from our support team.</p>
                        <form class="space-y-4">
                            <div>
                                <label for="feedback-message" class="block text-sm font-medium text-gray-700 dark:text-gray-300">Your Feedback</label>
                                <textarea id="feedback-message" rows="5" class="mt-1 block w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-md shadow-sm bg-gray-100 dark:bg-gray-700 text-gray-900 dark:text-white transition-colors duration-200"></textarea>
                            </div>
                            <button type="submit" class="px-6 py-2 bg-purple-500 text-white rounded-md hover:bg-purple-600 transition-colors">Submit Feedback</button>
                        </form>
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
def academic_profile():
    return render_template_string(ACADEMIC_PROFILE_HTML)

@app.route('/career_exploration')
@login_required
def career_exploration():
    """Career exploration page - requires login"""
    return render_template_string(PROTECTED_PAGE_TEMPLATE, title="Career Exploration")

@app.route('/skill_assessment')
@login_required
def skill_assessment():
    """Skill assessment page - requires login"""
    return render_template_string(PROTECTED_PAGE_TEMPLATE, title="Skill Assessment")

@app.route('/progress_tracking')
@login_required
def progress_tracking():
    """Progress tracking page - requires login"""
    return render_template_string(PROTECTED_PAGE_TEMPLATE, title="Progress Tracking")

@app.route('/exams')
@login_required
def exams():
    """Exams page - requires login"""
    return render_template_string(PROTECTED_PAGE_TEMPLATE, title="Exams")

@app.route('/feedback')
@login_required
def feedback():
    """Feedback page - requires login"""
    return render_template_string(PROTECTED_PAGE_TEMPLATE, title="Feedback")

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
