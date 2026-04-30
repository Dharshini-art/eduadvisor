from flask import Flask, render_template_string, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime
from functools import wraps
import json
import requests
import time
import random
from flask_cors import CORS
import google.generativeai as genai
from flask import send_from_directory



# --- Flask App and Database Setup ---
app = Flask(__name__)
# IMPORTANT: Use a secure, complex secret key in a production environment
app.secret_key = os.environ.get('SECRET_KEY') or 'your_secret_key_here_change_in_production'

CORS(app)
# Database setup
DATABASE = 'eduadvisor.db'

def get_db_connection():
    """Establishes and returns a database connection."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    return conn

def get_user_profile(user_id):
    """Get user profile from database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_profiles WHERE user_id = ?", (user_id,))
    profile = cursor.fetchone()
    conn.close()
    return profile

def save_user_profile(user_id, profile_data):
    """Save user profile to database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Check if profile exists
        cursor.execute("SELECT id FROM user_profiles WHERE user_id = ?", (user_id,))
        existing_profile = cursor.fetchone()
        
        if existing_profile:
            # Update existing profile
            cursor.execute("""
                UPDATE user_profiles 
                SET full_name = ?, email = ?, phone = ?, profile_image = ?, 
                    last_updated = CURRENT_TIMESTAMP, assessments = ?, 
                    skill_score = ?, progress = ?
                WHERE user_id = ?
            """, (
                profile_data.get('name', ''),
                profile_data.get('email', ''),
                profile_data.get('phone', ''),
                profile_data.get('image', ''),
                profile_data.get('assessments', 0),
                profile_data.get('skillScore', 0),
                profile_data.get('progress', 0),
                user_id
            ))
        else:
            # Insert new profile
            cursor.execute("""
                INSERT INTO user_profiles 
                (user_id, full_name, email, phone, profile_image, assessments, skill_score, progress)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_id,
                profile_data.get('name', ''),
                profile_data.get('email', ''),
                profile_data.get('phone', ''),
                profile_data.get('image', ''),
                profile_data.get('assessments', 0),
                profile_data.get('skillScore', 0),
                profile_data.get('progress', 0)
            ))
        
        conn.commit()
        return True
    except Exception as e:
        print(f"Error saving profile: {e}")
        return False
    finally:
        conn.close()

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
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_id TEXT NOT NULL,
            message TEXT NOT NULL,
            is_user BOOLEAN NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_id TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT 1
        )
    ''')

    # Create progress table if it doesn't exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            academic_score REAL,
            skill_score REAL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Create user_profiles table to store user profile information
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            full_name TEXT,
            email TEXT,
            phone TEXT,
            profile_image TEXT,
            join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            assessments INTEGER DEFAULT 0,
            skill_score INTEGER DEFAULT 0,
            progress INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Create academic_profiles table to persist OCR analyses
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS academic_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            extracted_text TEXT,
            analysis_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Ensure backward compatibility if an older academic_profiles exists without new columns
    try:
        existing_cols = [row[1] for row in cursor.execute("PRAGMA table_info(academic_profiles)").fetchall()]
        if 'extracted_text' not in existing_cols:
            cursor.execute("ALTER TABLE academic_profiles ADD COLUMN extracted_text TEXT")
        if 'analysis_json' not in existing_cols:
            cursor.execute("ALTER TABLE academic_profiles ADD COLUMN analysis_json TEXT")
        if 'created_at' not in existing_cols:
            cursor.execute("ALTER TABLE academic_profiles ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
    except Exception as mig_err:
        # Log and continue; inserts will attempt a second-chance migration too
        print(f"Migration check for academic_profiles failed: {mig_err}")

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
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Dashboard</title>
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        /* Import the Inter font for a clean, modern look */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        
        :root {
            --bg-primary: linear-gradient(135deg, #ff6b35 0%, #f7931e 100%);
            --bg-secondary: rgba(255, 255, 255, 0.95);
            --text-primary: #1a202c;
            --text-secondary: #4a5568;
            --sidebar-bg: linear-gradient(180deg, #2c3e50 0%, #34495e 100%);
            --sidebar-text: #ecf0f1;
        }
        
        [data-theme="dark"] {
            --bg-primary: linear-gradient(135deg, #1a202c 0%, #2d3748 100%);
            --bg-secondary: rgba(26, 32, 44, 0.95);
            --text-primary: #f7fafc;
            --text-secondary: #e2e8f0;
            --sidebar-bg: linear-gradient(180deg, #1a202c 0%, #2d3748 100%);
            --sidebar-text: #f7fafc;
        }
        
        body { 
            font-family: 'Inter', sans-serif; 
            background: var(--bg-primary);
            min-height: 100vh;
            margin: 0;
            display: flex;
            transition: all 0.3s ease;
        }
        
        .sidebar {
            background: var(--sidebar-bg);
            width: 280px;
            min-height: 100vh;
            box-shadow: 4px 0 20px rgba(0, 0, 0, 0.15);
            position: fixed;
            left: 0;
            top: 0;
            z-index: 1000;
        }
        
        .main-content {
            margin-left: 280px;
            flex: 1;
            padding: 2rem;
            min-height: 100vh;
        }
        
        .nav-item {
            display: flex;
            align-items: center;
            padding: 1rem 1.5rem;
            margin: 0.25rem 1rem;
            border-radius: 12px;
            color: var(--sidebar-text) !important;
            text-decoration: none;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            font-weight: 500;
            position: relative;
            overflow: hidden;
        }
        
        .nav-item:hover {
            background: linear-gradient(135deg, rgba(52, 152, 219, 0.2) 0%, rgba(155, 89, 182, 0.2) 100%);
            transform: translateX(8px);
            box-shadow: 0 4px 15px rgba(52, 152, 219, 0.3);
        }
        
        .nav-item.active {
            background: linear-gradient(135deg, #3498db 0%, #9b59b6 100%);
            box-shadow: 0 6px 20px rgba(52, 152, 219, 0.4);
            transform: translateX(8px);
        }
        
        .nav-item i {
            margin-right: 1rem;
            font-size: 1.1rem;
            width: 20px;
            text-align: center;
        }
        
        .dashboard-card {
            background: var(--bg-secondary);
            backdrop-filter: blur(10px);
            border-radius: 24px;
            padding: 2.5rem;
            box-shadow: 0 15px 35px rgba(0, 0, 0, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.2);
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            cursor: pointer;
            position: relative;
            overflow: hidden;
            text-decoration: none;
            color: inherit;
        }
        
        .dashboard-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: linear-gradient(135deg, rgba(52, 152, 219, 0.05) 0%, rgba(155, 89, 182, 0.05) 100%);
            opacity: 0;
            transition: opacity 0.4s ease;
        }
        
        .dashboard-card:hover::before {
            opacity: 1;
        }
        
        .dashboard-card:hover {
            transform: translateY(-12px) scale(1.02);
            box-shadow: 0 25px 50px rgba(0, 0, 0, 0.15);
        }
        
        .dashboard-card h3 {
            color: var(--text-primary);
        }
        
        .dashboard-card p {
            color: var(--text-secondary);
        }
        
        .profile-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 20px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: 0 10px 30px rgba(102, 126, 234, 0.3);
        }
        
        .logout-btn {
            color: #e74c3c !important;
            margin-top: 2rem;
            padding-top: 1rem;
            border-top: 1px solid rgba(231, 76, 60, 0.2);
        }
        
        .logout-btn:hover {
            background: rgba(231, 76, 60, 0.1);
            color: #c0392b !important;
        }
        
        .theme-toggle {
            position: absolute;
            bottom: 5rem;
            left: 1.5rem;
            right: 1.5rem;
            padding: 1rem;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            color: var(--sidebar-text);
            font-weight: 500;
            display: flex;
            align-items: center;
            justify-content: space-between;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .theme-toggle:hover {
            background: rgba(255, 255, 255, 0.15);
        }
        
        .welcome-text {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            font-weight: 800;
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
        
        .fade-in-up {
            animation: fadeInUp 0.6s ease forwards;
        }
        
        .stat-number {
            font-size: 2.5rem;
            font-weight: 800;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .profile-image {
            width: 80px;
            height: 80px;
            border-radius: 50%;
            object-fit: cover;
            border: 3px solid rgba(255, 255, 255, 0.3);
        }
        
        .profile-details {
            display: flex;
            align-items: center;
            gap: 1rem;
            margin-bottom: 1.5rem;
        }
        
        .modal {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.7);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 2000;
            padding: 1rem;
        }
        
        .modal.hidden {
            display: none;
        }
        
        .modal-content {
            background: white;
            border-radius: 20px;
            padding: 2rem;
            max-width: 500px;
            width: 100%;
            max-height: 80vh;
            overflow-y: auto;
        }
        
        [data-theme="dark"] .modal-content {
            background: #2d3748;
            color: #f7fafc;
        }
        
        .form-group {
            margin-bottom: 1.5rem;
        }
        
        .form-label {
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 600;
            color: var(--text-primary);
        }
        
        .form-input {
            width: 100%;
            padding: 0.75rem;
            border: 2px solid #e2e8f0;
            border-radius: 12px;
            font-size: 1rem;
            transition: border-color 0.3s ease;
            background: white;
        }
        
        [data-theme="dark"] .form-input {
            background: #4a5568;
            border-color: #4a5568;
            color: #f7fafc;
        }
        
        .form-input:focus {
            outline: none;
            border-color: #3498db;
            box-shadow: 0 0 0 3px rgba(52, 152, 219, 0.1);
        }
        
        .btn-primary {
            background: linear-gradient(135deg, #3498db 0%, #9b59b6 100%);
            color: white;
            border: none;
            padding: 0.75rem 2rem;
            border-radius: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            width: 100%;
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(52, 152, 219, 0.3);
        }
        
        .profile-image-upload {
            position: relative;
            display: inline-block;
            margin-bottom: 1rem;
        }
        
        .profile-image-preview {
            width: 100px;
            height: 100px;
            border-radius: 50%;
            object-fit: cover;
            border: 3px solid #e2e8f0;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .profile-image-preview:hover {
            border-color: #3498db;
            transform: scale(1.05);
        }
        
        .upload-overlay {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.5);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            opacity: 0;
            transition: opacity 0.3s ease;
            cursor: pointer;
        }
        
        .profile-image-upload:hover .upload-overlay {
            opacity: 1;
        }
    </style>
</head>
<body data-theme="light">
    <!-- Sidebar -->
    <div class="sidebar">
        <!-- Logo/Brand -->
        <div class="p-6 border-b border-gray-600">
            <h2 class="text-2xl font-bold" style="color: var(--sidebar-text);">EduAdvisor</h2>
        </div>
        
        <!-- Navigation Menu -->
        <nav class="mt-6">
            <a href="#" class="nav-item active" data-section="dashboard">
                <i class="fas fa-tachometer-alt"></i>
                Dashboard
            </a>
            <a href="{{ url_for('academic_profile') }}" 
   class="nav-link flex items-center p-3 rounded-xl hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200 text-white">
   <i class="fas fa-user-graduate w-5 mr-3"></i>
   Academic Profile
</a>
            <a href="{{ url_for('career_exploration') }}"
   class="nav-link flex items-center p-3 rounded-xl text-white hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200">
   <i class="fas fa-search-dollar w-5 mr-3"></i>
   Career Exploration
</a>

<a href="{{ url_for('exams') }}" 
   class="nav-link flex items-center p-3 rounded-xl text-white hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200">
   <i class="fas fa-pencil-alt w-5 mr-3"></i>
   Entrance Exams
</a>

<a href="{{ url_for('skill_assessment') }}" 
   class="nav-link flex items-center p-3 rounded-xl text-white hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200">
   <i class="fas fa-tasks w-5 mr-3"></i>
   Skill Assessment
</a>

<a href="{{ url_for('progress_tracking') }}" 
   class="nav-link flex items-center p-3 rounded-xl text-white hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200">
   <i class="fas fa-chart-line w-5 mr-3"></i>
   Progress Tracking
</a>

<a href="{{ url_for('feedback') }}" 
   class="nav-link flex items-center p-3 rounded-xl text-white hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors duration-200">
   <i class="fas fa-comments w-5 mr-3"></i>
   Feedback
</a>

            
            <!-- Logout Button -->
            <a href="#" class="nav-item logout-btn" onclick="logout()">
                <i class="fas fa-sign-out-alt"></i>
                Logout
            </a>
        </nav>
        
        <!-- Theme Toggle -->
        <div class="theme-toggle" onclick="toggleTheme()">
            <span>Theme</span>
            <i class="fas fa-sun text-yellow-400" id="theme-icon"></i>
        </div>
    </div>
    
    <!-- Main Content -->
    <div class="main-content">
        <!-- Dashboard Section -->
        <div id="dashboard-section">
            <!-- Profile Welcome Card -->
            <div class="profile-card fade-in-up">
                <div class="profile-details">
                    <img id="profile-image-display" src="https://via.placeholder.com/80x80/667eea/ffffff?text=U" 
                         alt="Profile" class="profile-image">
                    <div>
                        <h1 class="text-3xl font-bold mb-2">Welcome back, <span id="user-name">Student</span>!</h1>
                        <p class="opacity-90">Ready to explore your academic journey today?</p>
                        <div class="text-sm opacity-80 mt-2">
                            <div><i class="fas fa-envelope mr-2"></i><span id="user-email">Not set</span></div>
                            <div><i class="fas fa-phone mr-2"></i><span id="user-phone">Not set</span></div>
                        </div>
                    </div>
                    <button onclick="editProfile()" class="ml-auto bg-white bg-opacity-20 px-4 py-2 rounded-lg hover:bg-opacity-30 transition-all">
                        <i class="fas fa-edit"></i> Edit
                    </button>
                </div>
                <div class="grid grid-cols-3 gap-4 text-center">
                    <div>
                        <div class="stat-number text-white" id="courses-completed">12</div>
                        <div class="text-sm opacity-80">Assessments</div>
                    </div>
                    <div>
                        <div class="stat-number text-white" id="skill-score">85</div>
                        <div class="text-sm opacity-80">Skill Score</div>
                    </div>
                    <div>
                        <div class="stat-number text-white" id="progress-percent">67</div>
                        <div class="text-sm opacity-80">% Complete</div>
                    </div>
                </div>
            </div>
            
            <!-- Main Dashboard Grid -->
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
                <!-- Academic Profile Card -->
                <a href="{{ url_for('academic_profile') }}" class="dashboard-card fade-in-up" style="animation-delay: 0.1s">
    <div class="relative z-10 text-center">
        <div class="w-16 h-16 mx-auto mb-6 rounded-2xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center">
            <i class="fas fa-user-graduate text-2xl text-white"></i>
        </div>
        <h3 class="text-xl font-bold mb-2">Academic Profile</h3>
        <p class="text-sm mb-4">Manage your educational background and achievements</p>
        <div class="flex justify-center">
            <div class="w-8 h-1 bg-gradient-to-r from-blue-500 to-indigo-600 rounded-full"></div>
        </div>
    </div>
</a>

                
<!-- Career Exploration Card -->
<a href="{{ url_for('career_exploration') }}" class="dashboard-card fade-in-up" style="animation-delay: 0.2s">
    <div class="relative z-10 text-center">
        <div class="w-16 h-16 mx-auto mb-6 rounded-2xl bg-gradient-to-br from-green-500 to-teal-600 flex items-center justify-center">
            <i class="fas fa-compass text-2xl text-white"></i>
        </div>
        <h3 class="text-xl font-bold mb-2">Career Exploration</h3>
        <p class="text-sm mb-4">Discover career paths that match your interests</p>
        <div class="flex justify-center">
            <div class="w-8 h-1 bg-gradient-to-r from-green-500 to-teal-600 rounded-full"></div>
        </div>
    </div>
</a>

<!-- Skill Assessment Card -->
<a href="{{ url_for('skill_assessment') }}" class="dashboard-card fade-in-up" style="animation-delay: 0.3s">
    <div class="relative z-10 text-center">
        <div class="w-16 h-16 mx-auto mb-6 rounded-2xl bg-gradient-to-br from-purple-500 to-pink-600 flex items-center justify-center">
            <i class="fas fa-tasks text-2xl text-white"></i>
        </div>
        <h3 class="text-xl font-bold mb-2">Skill Assessment</h3>
        <p class="text-sm mb-4">Evaluate your strengths and areas for improvement</p>
        <div class="flex justify-center">
            <div class="w-8 h-1 bg-gradient-to-r from-purple-500 to-pink-600 rounded-full"></div>
        </div>
    </div>
</a>

<!-- Entrance Exams Card -->
<a href="{{ url_for('exams') }}" class="dashboard-card fade-in-up" style="animation-delay: 0.4s">
    <div class="relative z-10 text-center">
        <div class="w-16 h-16 mx-auto mb-6 rounded-2xl bg-gradient-to-br from-red-500 to-pink-600 flex items-center justify-center">
            <i class="fas fa-pencil-alt text-2xl text-white"></i>
        </div>
        <h3 class="text-xl font-bold mb-2">Entrance Exams</h3>
        <p class="text-sm mb-4">Prepare for competitive entrance examinations</p>
        <div class="flex justify-center">
            <div class="w-8 h-1 bg-gradient-to-r from-red-500 to-pink-600 rounded-full"></div>
        </div>
    </div>
</a>

<!-- Progress Tracking Card -->
<a href="{{ url_for('progress_tracking') }}" class="dashboard-card fade-in-up" style="animation-delay: 0.5s">
    <div class="relative z-10 text-center">
        <div class="w-16 h-16 mx-auto mb-6 rounded-2xl bg-gradient-to-br from-yellow-500 to-orange-600 flex items-center justify-center">
            <i class="fas fa-chart-line text-2xl text-white"></i>
        </div>
        <h3 class="text-xl font-bold mb-2">Progress Tracking</h3>
        <p class="text-sm mb-4">Monitor your learning journey and achievements</p>
        <div class="flex justify-center">
            <div class="w-8 h-1 bg-gradient-to-r from-yellow-500 to-orange-600 rounded-full"></div>
        </div>
    </div>
</a>

<!-- Feedback Card -->
<a href="{{ url_for('feedback') }}" class="dashboard-card fade-in-up" style="animation-delay: 0.6s">
    <div class="relative z-10 text-center">
        <div class="w-16 h-16 mx-auto mb-6 rounded-2xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center">
            <i class="fas fa-comments text-2xl text-white"></i>
        </div>
        <h3 class="text-xl font-bold mb-2">Feedback</h3>
        <p class="text-sm mb-4">Share your experience and get support</p>
        <div class="flex justify-center">
            <div class="w-8 h-1 bg-gradient-to-r from-cyan-500 to-blue-600 rounded-full"></div>
        </div>
    </div>
</a>

        
    <!-- Profile Setup Modal -->
    <div id="profile-modal" class="modal">
        <div class="modal-content">
            <h2 class="text-2xl font-bold mb-6 text-center">Welcome to EduAdvisor!</h2>
            <p class="text-gray-600 mb-6 text-center">Please complete your profile to get started.</p>
            
            <div class="form-group text-center">
                <div class="profile-image-upload">
                    <img id="profile-preview" src="https://via.placeholder.com/100x100/667eea/ffffff?text=U" 
                         alt="Profile" class="profile-image-preview">
                    <div class="upload-overlay">
                        <i class="fas fa-camera text-white text-xl"></i>
                    </div>
                    <input type="file" id="profile-image-input" accept="image/*" style="display: none;">
                </div>
            </div>
            
            <div class="form-group">
                <label class="form-label" for="name-input">Full Name *</label>
                <input type="text" id="name-input" class="form-input" placeholder="Enter your full name" required>
            </div>
            
            <div class="form-group">
                <label class="form-label" for="email-input">Email Address *</label>
                <input type="email" id="email-input" class="form-input" placeholder="Enter your email" required>
            </div>
            
            <div class="form-group">
                <label class="form-label" for="phone-input">Phone Number</label>
                <input type="tel" id="phone-input" class="form-input" placeholder="Enter your phone number">
            </div>
            
            <button onclick="saveProfile()" class="btn-primary">
                Get Started
            </button>
        </div>
    </div>

    <!-- Edit Profile Modal -->
    <div id="edit-profile-modal" class="modal hidden">
        <div class="modal-content">
            <div class="flex justify-between items-center mb-6">
                <h2 class="text-2xl font-bold">Edit Profile</h2>
                <button onclick="closeEditProfile()" class="text-2xl hover:text-gray-500">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            
            <div class="form-group text-center">
                <div class="profile-image-upload">
                    <img id="edit-profile-preview" src="https://via.placeholder.com/100x100/667eea/ffffff?text=U" 
                         alt="Profile" class="profile-image-preview">
                    <div class="upload-overlay">
                        <i class="fas fa-camera text-white text-xl"></i>
                    </div>
                    <input type="file" id="edit-profile-image-input" accept="image/*" style="display: none;">
                </div>
            </div>
            
            <div class="form-group">
                <label class="form-label" for="edit-name-input">Full Name *</label>
                <input type="text" id="edit-name-input" class="form-input" required>
            </div>
            
            <div class="form-group">
                <label class="form-label" for="edit-email-input">Email Address *</label>
                <input type="email" id="edit-email-input" class="form-input" required>
            </div>
            
            <div class="form-group">
                <label class="form-label" for="edit-phone-input">Phone Number</label>
                <input type="tel" id="edit-phone-input" class="form-input">
            </div>
            
            <button onclick="updateProfile()" class="btn-primary">
                Update Profile
            </button>
        </div>
    </div>
    
    <script>
        // Theme Management
        function toggleTheme() {
            const body = document.body;
            const themeIcon = document.getElementById('theme-icon');
            const currentTheme = body.getAttribute('data-theme');
            
            if (currentTheme === 'light') {
                body.setAttribute('data-theme', 'dark');
                themeIcon.className = 'fas fa-moon text-blue-400';
                localStorage.setItem('eduadvisor_theme', 'dark');
            } else {
                body.setAttribute('data-theme', 'light');
                themeIcon.className = 'fas fa-sun text-yellow-400';
                localStorage.setItem('eduadvisor_theme', 'light');
            }
        }
        
        function loadTheme() {
            const savedTheme = localStorage.getItem('eduadvisor_theme') || 'light';
            document.body.setAttribute('data-theme', savedTheme);
            const themeIcon = document.getElementById('theme-icon');
            if (savedTheme === 'dark') {
                themeIcon.className = 'fas fa-moon text-blue-400';
            } else {
                themeIcon.className = 'fas fa-sun text-yellow-400';
            }
        }

        // Profile Image Handling
        function setupImageUpload() {
            const profileImageInput = document.getElementById('profile-image-input');
            const profilePreview = document.getElementById('profile-preview');
            const profileImageUpload = document.querySelector('.profile-image-upload');
            
            const editProfileImageInput = document.getElementById('edit-profile-image-input');
            const editProfilePreview = document.getElementById('edit-profile-preview');
            const editProfileImageUpload = document.querySelector('#edit-profile-modal .profile-image-upload');

            // Initial setup
            profileImageUpload.addEventListener('click', () => profileImageInput.click());
            editProfileImageUpload.addEventListener('click', () => editProfileImageInput.click());

            profileImageInput.addEventListener('change', function(event) {
                handleImageUpload(event, profilePreview);
            });

            editProfileImageInput.addEventListener('change', function(event) {
                handleImageUpload(event, editProfilePreview);
            });
        }

        function handleImageUpload(event, previewElement) {
            const file = event.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    previewElement.src = e.target.result;
                };
                reader.readAsDataURL(file);
            }
        }

        // Profile Management
        function loadProfile() {
            const profile = JSON.parse(localStorage.getItem('eduadvisor_profile'));
            if (!profile || !profile.name || !profile.email) {
                document.getElementById('profile-modal').classList.remove('hidden');
            } else {
                document.getElementById('profile-modal').classList.add('hidden');
                displayProfile(profile);
                loadUserStats();
            }
        }
        
        function displayProfile(profile) {
            document.getElementById('user-name').textContent = profile.name;
            document.getElementById('user-email').textContent = profile.email || 'Not set';
            document.getElementById('user-phone').textContent = profile.phone || 'Not set';
            
            if (profile.image) {
                document.getElementById('profile-image-display').src = profile.image;
            }
        }
        
        function saveProfile() {
            const name = document.getElementById('name-input').value.trim();
            const email = document.getElementById('email-input').value.trim();
            const phone = document.getElementById('phone-input').value.trim();
            const image = document.getElementById('profile-preview').src;
            
            if (!name || !email) {
                alert('Please fill in required fields (Name and Email)');
                return;
            }
            
            if (!validateEmail(email)) {
                alert('Please enter a valid email address');
                return;
            }
            
            const profile = {
                name: name,
                email: email,
                phone: phone,
                image: image,
                joinDate: new Date().toISOString(),
                assessments: Math.floor(Math.random() * 20) + 5,
                skillScore: Math.floor(Math.random() * 30) + 70,
                progress: Math.floor(Math.random() * 40) + 50
            };
            
            localStorage.setItem('eduadvisor_profile', JSON.stringify(profile));
            displayProfile(profile);
            document.getElementById('profile-modal').classList.add('hidden');
            loadUserStats();
        }
        
        function editProfile() {
            const profile = JSON.parse(localStorage.getItem('eduadvisor_profile'));
            if (profile) {
                document.getElementById('edit-name-input').value = profile.name;
                document.getElementById('edit-email-input').value = profile.email;
                document.getElementById('edit-phone-input').value = profile.phone || '';
                document.getElementById('edit-profile-preview').src = profile.image || 'https://via.placeholder.com/100x100/667eea/ffffff?text=U';
                document.getElementById('edit-profile-modal').classList.remove('hidden');
            }
        }
        
        function closeEditProfile() {
            document.getElementById('edit-profile-modal').classList.add('hidden');
        }
        
        function updateProfile() {
            const name = document.getElementById('edit-name-input').value.trim();
            const email = document.getElementById('edit-email-input').value.trim();
            const phone = document.getElementById('edit-phone-input').value.trim();
            const image = document.getElementById('edit-profile-preview').src;
            
            if (!name || !email) {
                alert('Please fill in required fields (Name and Email)');
                return;
            }
            
            if (!validateEmail(email)) {
                alert('Please enter a valid email address');
                return;
            }
            
            const profile = JSON.parse(localStorage.getItem('eduadvisor_profile'));
            profile.name = name;
            profile.email = email;
            profile.phone = phone;
            profile.image = image;
            
            localStorage.setItem('eduadvisor_profile', JSON.stringify(profile));
            displayProfile(profile);
            closeEditProfile();
        }
        
        function validateEmail(email) {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            return emailRegex.test(email);
        }
        
        function loadUserStats() {
            const profile = JSON.parse(localStorage.getItem('eduadvisor_profile'));
            if (profile) {
                document.getElementById('courses-completed').textContent = profile.assessments;
                document.getElementById('skill-score').textContent = profile.skillScore;
                document.getElementById('progress-percent').textContent = profile.progress;
            }
        }
        

        function clearUserData() {
        
        localStorage.removeItem('eduadvisor_theme');
    }

    // Logout function
    function logout() {
        if (confirm('Are you sure you want to logout?')) {
            clearUserData();
            redirectToLogin();
        }
    }

    // Redirect to login page
    function redirectToLogin() {
        window.location.href = "\login"; // <-- change path if login page is in another folder
    }
        // Navigation Management
        function navigateToSection(sectionName) {
            // Hide all sections
            const sections = ['dashboard', 'academic-profile', 'career-exploration', 'skill-assessment', 'entrance-exams', 'progress-tracking', 'feedback'];
            sections.forEach(section => {
                const element = document.getElementById(section + '-section');
                if (element) {
                    element.classList.add('hidden');
                }
            });
            
            // Show selected section
            const targetSection = document.getElementById(sectionName + '-section');
            if (targetSection) {
                targetSection.classList.remove('hidden');
            }
            
            // Update active nav item
            document.querySelectorAll('.nav-item').forEach(item => {
                item.classList.remove('active');
            });
            const activeItem = document.querySelector(`[data-section="${sectionName}"]`);

            if (activeItem) {
                activeItem.classList.add('active');
            }
        }
        
        // Sidebar Navigation Event Listeners
        function setupNavigation() {
            document.querySelectorAll('.nav-item:not(.logout-btn)').forEach(item => {
                item.addEventListener('click', (e) => {
                    e.preventDefault();
                    const section = item.dataset.section;
                    if (section) {
                        navigateToSection(section);
                    }
                });
            });
        }
        
        // Initialize on page load
        document.addEventListener('DOMContentLoaded', () => {
            loadTheme();
            setupImageUpload();
            setupNavigation();
            loadProfile();
        });
        
        // Add keyboard navigation
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                // Close edit profile modal
                if (!document.getElementById('edit-profile-modal').classList.contains('hidden')) {
                    closeEditProfile();
                }
                // Don't allow closing profile modal with escape if no profile exists
                else {
                    const userName = JSON.parse(localStorage.getItem('eduadvisor_profile'))?.name;
                    if (userName && !document.getElementById('profile-modal').classList.contains('hidden')) {
                        document.getElementById('profile-modal').classList.add('hidden');
                    }
                }
            }
        });
        
        // Allow Enter key to save profile
        document.getElementById('name-input').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                saveProfile();
            }
        });
        
        document.getElementById('email-input').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                saveProfile();
            }
        });
        
        document.getElementById('phone-input').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                saveProfile();
            }
        });

        // Smooth animations for theme transitions
        document.body.style.transition = 'all 0.3s ease';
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
    <!-- Tailwind CSS for styling -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <!-- Tesseract.js for Optical Character Recognition (OCR) -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/tesseract.js/4.1.1/tesseract.min.js"></script>
    <style>
        /* Import the Inter font for a clean, modern look */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        body { font-family: 'Inter', sans-serif; }
        
        /* Custom styles for card and button animations */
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
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        .upload-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(168, 85, 247, 0.4);
        }
    </style>
</head>
<body class="bg-gray-100 min-h-screen flex items-center justify-center p-4">

    <!-- Main container with responsive layout -->
    <div class="w-full max-w-4xl space-y-8">
        <!-- Application Card -->
        <div class="upload-card p-8 md:p-12 text-center">
            <h1 class="text-3xl md:text-4xl font-extrabold text-gray-900 mb-2">EduAdvisor</h1>
            <p class="text-lg text-gray-600 mb-8">
                Get personalized academic and career recommendations. Just upload your 12th-grade marksheet!
            </p>

            <!-- File Upload Section -->
            <div id="file-upload-section" class="flex flex-col items-center space-y-6">
                <div class="relative w-full border-2 border-dashed border-gray-300 rounded-lg p-6 hover:border-purple-400 transition-all cursor-pointer">
                    <!-- The input for the file. Opacity 0 makes it invisible but functional. -->
                    <input type="file" id="marksheet-upload" class="absolute inset-0 w-full h-full opacity-0 cursor-pointer" accept="image/*">
                    <div class="flex flex-col items-center justify-center space-y-2 text-gray-500">
                        <i class="fas fa-cloud-upload-alt text-4xl text-purple-500"></i>
                        <p class="font-medium text-lg">Drag & Drop your marksheet here</p>
                        <p class="text-sm">or click to browse</p>
                    </div>
                </div>

                <button id="analyze-btn" class="upload-btn text-white font-bold py-3 px-8 rounded-full shadow-lg text-lg focus:outline-none focus:ring-2 focus:ring-purple-600 focus:ring-opacity-50 transition-all transform scale-100 disabled:opacity-50 disabled:cursor-not-allowed" disabled>
                    Analyze My Marksheet
                </button>
            </div>
            
            <!-- Loading and Status Section -->
            <div id="status-section" class="hidden mt-8">
                <div class="flex flex-col items-center space-y-4">
                    <div class="animate-spin rounded-full h-12 w-12 border-4 border-t-4 border-purple-500 border-opacity-20 border-t-purple-500"></div>
                    <p id="status-text" class="text-gray-700 text-lg font-medium">Processing marksheet...</p>
                </div>
            </div>
        </div>

        <!-- Recommendations Display Section -->
        <div id="recommendations-card" class="upload-card p-8 md:p-12 hidden">
            <h2 class="text-2xl md:text-3xl font-bold text-gray-800 mb-6 text-center">Your Career Path Analysis</h2>
            
            <div class="space-y-6">
                <!-- Strengths Section populated by the API -->
                <div id="strengths-section">
                    <h3 class="text-xl font-semibold text-gray-700 mb-2">Strengths</h3>
                    <ul id="strengths-list" class="list-disc list-inside text-gray-600 space-y-1"></ul>
                </div>
                
                <!-- Recommendations Section populated by the API -->
                <div id="recommendations-section">
                    <h3 class="text-xl font-semibold text-gray-700 mb-2">Top Career Recommendations</h3>
                    <div id="recommendations-list" class="space-y-4"></div>
                </div>

                <!-- Next Steps Section populated by the API -->
                <div id="next-steps-section">
                    <h3 class="text-xl font-semibold text-gray-700 mb-2">Next Academic Steps</h3>
                    <ul id="next-steps-list" class="list-disc list-inside text-gray-600 space-y-1"></ul>
                </div>
            </div>
        </div>
    </div>

    <!-- JavaScript for OCR and API Call -->
    <script>
        document.addEventListener('DOMContentLoaded', () => {
            // Get references to all necessary DOM elements
            const fileInput = document.getElementById('marksheet-upload');
            const analyzeBtn = document.getElementById('analyze-btn');
            const statusSection = document.getElementById('status-section');
            const statusText = document.getElementById('status-text');
            const recommendationsCard = document.getElementById('recommendations-card');
            const strengthsList = document.getElementById('strengths-list');
            const recommendationsList = document.getElementById('recommendations-list');
            const nextStepsList = document.getElementById('next-steps-list');

            // Enable the analyze button when a file is selected
            fileInput.addEventListener('change', () => {
                analyzeBtn.disabled = fileInput.files.length === 0;
            });

            // Handle the button click to start the analysis process
            analyzeBtn.addEventListener('click', async () => {
                const file = fileInput.files[0];
                if (!file) {
                    // This should not happen due to the disabled state, but it's a good safety check
                    alert('Please upload an image file.');
                    return;
                }

                // Show the loading/status section and hide the results card
                statusSection.classList.remove('hidden');
                recommendationsCard.classList.add('hidden');
                statusText.textContent = "Analyzing image with OCR...";

                try {
                    // Step 1: Perform OCR using Tesseract.js
                    // This recognizes text from the image file asynchronously
                    const { data: { text } } = await Tesseract.recognize(
                        file,
                        'eng',
                        { logger: m => {
                            if (m.status === 'recognizing text') {
                                // Update the user on the OCR progress
                                statusText.textContent = `OCR Progress: ${(m.progress * 100).toFixed(0)}%`;
                            }
                        }}
                    );

                    statusText.textContent = "Sending data to AI for analysis...";

                    // Step 2: Send the extracted text to the backend API
                    const response = await fetch('http://127.0.0.1:5000/api/analyze-marksheet', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        // Send the extracted text in a JSON object
                        body: JSON.stringify({ extractedText: text })
                    });

                    // Check if the API request was successful
                    if (!response.ok) {
                        const errorData = await response.json();
                        throw new Error(errorData.error || 'Failed to get recommendations from the server.');
                    }

                    // Step 3: Parse the JSON response from the backend
                    const result = await response.json();
                    const analysis = result.analysis;

                    // Step 4: Display the recommendations on the page
                    displayRecommendations(analysis);

                } catch (error) {
                    // Handle and display any errors that occur during the process
                    statusText.textContent = "An error occurred. Please check the console for details.";
                    console.error('Error:', error);
                } finally {
                    // Hide the loading status regardless of success or failure
                    statusSection.classList.add('hidden');
                }
            });

            // A helper function to populate the HTML with the API's response data
            function displayRecommendations(analysis) {
                // Clear any previous recommendations
                strengthsList.innerHTML = '';
                recommendationsList.innerHTML = '';
                nextStepsList.innerHTML = '';
                
                // Show the recommendations card
                recommendationsCard.classList.remove('hidden');

                // Populate Strengths section
                if (analysis.strengths && analysis.strengths.length > 0) {
                    analysis.strengths.forEach(strength => {
                        const li = document.createElement('li');
                        li.textContent = strength;
                        strengthsList.appendChild(li);
                    });
                } else {
                     strengthsList.textContent = "No specific strengths were identified from the marksheet.";
                }

                // Populate Recommendations section
                if (analysis.recommendations && analysis.recommendations.length > 0) {
                    analysis.recommendations.forEach(rec => {
                        const recDiv = document.createElement('div');
                        recDiv.className = "p-4 bg-gray-50 rounded-lg shadow-sm";
                        recDiv.innerHTML = `
                            <h4 class="text-md font-bold text-purple-700">${rec.careerField}</h4>
                            <p class="text-gray-600 text-sm mt-1">Confidence: <span class="font-semibold">${rec.confidenceLevel}</span></p>
                            <p class="text-gray-500 text-sm mt-2"><strong>Options:</strong> ${rec.specificOptions.join(', ')}</p>
                        `;
                        recommendationsList.appendChild(recDiv);
                    });
                } else {
                    recommendationsList.textContent = "No career recommendations could be generated from the provided data.";
                }

                // Populate Next Steps section
                if (analysis.nextSteps && analysis.nextSteps.length > 0) {
                    analysis.nextSteps.forEach(step => {
                        const li = document.createElement('li');
                        li.textContent = step;
                        nextStepsList.appendChild(li);
                    });
                } else {
                    nextStepsList.textContent = "No next steps were provided.";
                }
            }
        });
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
    <title>EduAdvisor | Professional Career Explorer</title>
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Font Awesome for icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <!-- Chart.js for data visualization -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/3.9.1/chart.min.js"></script>
    <style>
        /* Import the Inter font for a clean, modern look */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        
        body { 
            font-family: 'Inter', sans-serif; 
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            min-height: 100vh;
            color: #e2e8f0;
        }
        
        .card {
            background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
            border: 1px solid #475569;
            border-radius: 24px;
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.3);
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
            cursor: pointer;
            padding: 2.5rem;
            text-align: center;
            position: relative;
            overflow: hidden;
        }
        
        .card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%);
            opacity: 0;
            transition: opacity 0.4s ease;
        }
        
        .card:hover::before {
            opacity: 1;
        }
        
        .card:hover {
            transform: translateY(-12px) scale(1.05);
            box-shadow: 0 20px 50px rgba(99, 102, 241, 0.3);
            border-color: #6366f1;
        }
        
        .loading-spinner {
            border: 4px solid rgba(255, 255, 255, 0.2);
            border-radius: 50%;
            border-top: 4px solid #6366f1;
            width: 50px;
            height: 50px;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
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
        
        .fade-in-up {
            animation: fadeInUp 0.6s ease forwards;
        }
        
        /* Custom scrollbar for the modal content */
        .custom-scrollbar::-webkit-scrollbar {
            width: 8px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
            background: #334155;
            border-radius: 10px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
            background: #64748b;
            border-radius: 10px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
            background: #94a3b8;
        }
        
        /* For the modal's background */
        .modal-bg {
            backdrop-filter: blur(12px);
            background-color: rgba(0, 0, 0, 0.7);
        }

        .modal-content-container {
            background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
            border: 1px solid #475569;
            border-radius: 24px;
            box-shadow: 0 25px 60px rgba(0, 0, 0, 0.5);
        }

        .stat-card {
            background: linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%);
            border: 1px solid rgba(99, 102, 241, 0.3);
            backdrop-filter: blur(10px);
        }
        
        .pulse-animation {
            animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
        }
        
        @keyframes pulse {
            0%, 100% {
                opacity: 1;
            }
            50% {
                opacity: .8;
            }
        }
    </style>
</head>
<body class="p-8">

    <!-- Main Container -->
    <div class="container mx-auto max-w-6xl">
        <header class="text-center mb-16">
            <h1 class="text-6xl font-extrabold text-white mb-4 tracking-tight">
                EduAdvisor | <span class="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-purple-600">Career Paths</span>
            </h1>
            <p class="text-xl text-slate-400 max-w-2xl mx-auto">Navigate your future with intelligent career insights and data-driven recommendations.</p>
        </header>

        <!-- Career Selection Grid -->
        <div id="career-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            <!-- Career cards will be inserted here by JavaScript -->
        </div>
    </div>

    <!-- Dynamic Modal for Detailed View -->
    <div id="career-modal" class="fixed inset-0 flex items-center justify-center p-4 z-50 modal-bg hidden">
        <div class="modal-content-container p-8 max-w-6xl w-full max-h-[90vh] overflow-y-auto custom-scrollbar">
            <div class="flex justify-between items-center mb-8">
                <h2 id="modal-title" class="text-4xl font-bold text-white"></h2>
                <button id="close-modal-btn" class="text-slate-400 hover:text-white transition-colors duration-300 hover:scale-110">
                    <i class="fas fa-times text-3xl"></i>
                </button>
            </div>
            
            <!-- Loading and Error States -->
            <div id="loading-state" class="text-center py-16">
                <div class="loading-spinner mx-auto mb-6"></div>
                <p class="text-slate-300 text-xl font-semibold pulse-animation">Analyzing career data...</p>
                <p class="text-slate-500 text-sm mt-2">Generating comprehensive insights</p>
            </div>
            <div id="error-state" class="text-center py-16 hidden">
                <i class="fas fa-exclamation-triangle text-red-400 text-5xl mb-6"></i>
                <p id="error-message" class="text-red-300 text-xl font-bold mb-2">Unable to load career data</p>
                <p class="text-slate-500 text-base">Please try again or contact support if the issue persists</p>
                <button id="retry-btn" class="mt-6 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold transition-colors">
                    Try Again
                </button>
            </div>

            <!-- Content Container -->
            <div id="modal-content" class="space-y-12 hidden">
                <!-- Data analysis and graph will be dynamically injected here -->
            </div>
        </div>
    </div>
    
    <script>
        // --- Core Application Logic ---

        // Get DOM elements
        const careerGrid = document.getElementById('career-grid');
        const modal = document.getElementById('career-modal');
        const modalTitle = document.getElementById('modal-title');
        const modalContent = document.getElementById('modal-content');
        const loadingState = document.getElementById('loading-state');
        const errorState = document.getElementById('error-state');
        const errorMessageElem = document.getElementById('error-message');
        const closeModalBtn = document.getElementById('close-modal-btn');
        const retryBtn = document.getElementById('retry-btn');
        let myChart = null;
        let currentCareer = null;

        // Define the list of careers and their icons
        const careers = [
            { name: "Engineering", icon: "fas fa-cogs", color: "blue", gradient: "from-blue-500 to-indigo-600" },
            { name: "Healthcare", icon: "fas fa-heartbeat", color: "red", gradient: "from-red-500 to-pink-600" },
            { name: "Arts and Science", icon: "fas fa-palette", color: "purple", gradient: "from-purple-500 to-pink-600" },
            { name: "Law", icon: "fas fa-gavel", color: "amber", gradient: "from-amber-500 to-orange-600" },
            { name: "Business", icon: "fas fa-chart-line", color: "green", gradient: "from-green-500 to-emerald-600" },
            { name: "Pure Science", icon: "fas fa-flask", color: "cyan", gradient: "from-cyan-500 to-blue-600" }
        ];

        // Mock data generator (simulates API response)
        const generateMockData = (careerName) => {
            const baseScores = {
                "Engineering": [65, 78, 85],
                "Healthcare": [75, 82, 87],
                "Arts and Science": [60, 72, 78],
                "Law": [68, 76, 81],
                "Business": [72, 80, 86],
                "Pure Science": [68, 75, 82]
            };

            const drivers = {
                "Engineering": ["Technological innovation", "Infrastructure development", "Automation demand", "Green technology"],
                "Healthcare": ["Aging population", "Medical breakthroughs", "Preventive care focus", "Telemedicine growth"],
                "Arts and Science": ["Digital media expansion", "Interdisciplinary research", "Creative technology", "Cultural preservation"],
                "Law": ["Regulatory complexity", "Digital rights issues", "International commerce", "Legal tech adoption"],
                "Business": ["Global market expansion", "Digital transformation", "Sustainability focus", "Data-driven decisions"],
                "Pure Science": ["Climate change urgency", "Biotech advancement", "Space exploration", "Quantum computing"]
            };

            const challenges = {
                "Engineering": ["Skills gap", "Regulatory compliance", "Environmental concerns", "Cost pressures"],
                "Healthcare": ["Regulatory hurdles", "Rising costs", "Ethical considerations", "Access inequality"],
                "Arts and Science": ["Funding limitations", "Market recognition", "Technology integration", "Interdisciplinary barriers"],
                "Law": ["Technology disruption", "Regulatory changes", "Access to justice", "Professional ethics"],
                "Business": ["Market volatility", "Digital disruption", "Talent retention", "Sustainability pressures"],
                "Pure Science": ["Research funding", "Publication pressure", "Long development cycles", "Commercial viability"]
            };

            const timelines = {
                "Engineering": {
                    past: "• Industrial Revolution foundations • Steam engines & mechanization • Civil infrastructure development • Electrical power systems • Manufacturing automation • Transportation revolution",
                    present: "• Sustainable technology innovation • Smart city infrastructure • IoT and connected systems • Renewable energy solutions • Advanced materials science • Robotics and automation • AI integration in design",
                    future: "• Carbon-neutral engineering • Autonomous transportation systems • Space colonization infrastructure • Quantum computing hardware • Bioengineering solutions • Climate adaptation technologies • Smart materials revolution"
                },
                "Healthcare": {
                    past: "• Traditional herbal medicine • Discovery of antibiotics • X-ray and imaging • Surgical advancements • Vaccine development • Medical device innovation • Hospital system establishment",
                    present: "• Precision medicine • Telemedicine expansion • AI diagnostics • Gene therapy • Minimally invasive surgery • Digital health records • Personalized treatment plans • Preventive care focus",
                    future: "• Nanomedicine applications • Regenerative medicine • AI-powered drug discovery • Robotic surgery • Longevity treatments • Mental health integration • Global health equity • Bioprinting organs"
                },
                "Arts and Science": {
                    past: "• Renaissance artistic innovation • Scientific method development • Cultural preservation • Academic institutions • Artistic movements • Research methodologies • Creative documentation techniques",
                    present: "• Digital art and media • Science communication • Interactive exhibitions • Virtual reality experiences • Data visualization • Creative technologies • Interdisciplinary research • Cultural digitization",
                    future: "• AI-assisted creativity • Immersive storytelling • Augmented reality art • Scientific visualization • Cultural preservation tech • Creative collaboration platforms • Artistic biotechnology • Space-based art"
                },
                "Law": {
                    past: "• Ancient legal codes • Common law development • Constitutional frameworks • International law • Human rights evolution • Legal precedent systems • Court system establishment",
                    present: "• Digital law practice • Cyber law development • AI in legal research • Online dispute resolution • Privacy regulations • International trade law • Environmental law • Legal tech adoption",
                    future: "• AI-assisted legal analysis • Blockchain contracts • Virtual court systems • Automated legal services • Global digital rights • Space law development • Biotechnology regulations • Ethical AI governance"
                },
                "Business": {
                    past: "• Trade route establishment • Banking system development • Industrial organization • Corporate structures • Market economies • International commerce • Business education foundations",
                    present: "• Digital transformation • E-commerce platforms • Data-driven decisions • Global supply chains • Sustainable business models • Remote work culture • Startup ecosystems • Social responsibility focus",
                    future: "• AI-powered business operations • Circular economy models • Virtual business environments • Cryptocurrency integration • Space commerce • Sustainable supply chains • Automated decision making • Global digital markets"
                },
                "Pure Science": {
                    past: "• Scientific method establishment • Mathematical foundations • Natural philosophy • Laboratory development • Peer review systems • Scientific societies • Theoretical frameworks • Experimental techniques",
                    present: "• Big data analysis • Computational modeling • International collaborations • Advanced instrumentation • Interdisciplinary research • Open science initiatives • Citizen science • Real-time data sharing",
                    future: "• Quantum computing research • Interplanetary science • AI-driven discovery • Climate science solutions • Biotechnology breakthroughs • Space-based laboratories • Molecular engineering • Consciousness research"
                }
            };

            return {
                confidence: Math.floor(Math.random() * 20) + 75, // 75-95%
                growthScores: baseScores[careerName] || [70, 80, 85],
                keyDrivers: drivers[careerName] || ["Market demand", "Technology advancement", "Global trends", "Innovation"],
                challenges: challenges[careerName] || ["Competition", "Regulation", "Technology changes", "Skills gap"],
                past: timelines[careerName]?.past || "Historical development of the field.",
                present: timelines[careerName]?.present || "Current state and opportunities.",
                future: timelines[careerName]?.future || "Future outlook and potential."
            };
        };

        // Function to render the initial career cards
        const renderCareerCards = () => {
            careerGrid.innerHTML = careers.map((career, index) => `
                <div class="card group fade-in-up" data-career="${career.name}" style="animation-delay: ${index * 0.1}s">
                    <div class="relative z-10">
                        <div class="w-20 h-20 mx-auto mb-6 rounded-2xl bg-gradient-to-br ${career.gradient} flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                            <i class="${career.icon} text-3xl text-white"></i>
                        </div>
                        <h3 class="text-xl font-bold text-white mb-2">${career.name}</h3>
                        <p class="text-slate-400 text-sm">Explore career insights</p>
                        <div class="mt-4 flex justify-center">
                            <div class="w-8 h-1 bg-gradient-to-r ${career.gradient} rounded-full"></div>
                        </div>
                    </div>
                </div>
            `).join('');
        };

        // Function to show a section (loading, error, or content)
        const showSection = (sectionId) => {
            [loadingState, errorState, modalContent].forEach(el => el.classList.add('hidden'));
            
            // Destroy the chart if it exists before showing a new section
            if (myChart) {
                myChart.destroy();
                myChart = null;
            }

            document.getElementById(sectionId).classList.remove('hidden');
        };

        // Main function to handle card click and fetch data
        const handleCareerClick = async (event) => {
            const card = event.target.closest('.card');
            if (!card) return;

            const careerName = card.dataset.career;
            currentCareer = careerName;
            modalTitle.textContent = careerName;
            showSection('loading-state');
            modal.classList.remove('hidden');

            try {
                // Simulate API delay
                await new Promise(resolve => setTimeout(resolve, 1500));
                
                // Generate mock data (in a real app, this would be an API call)
                const data = generateMockData(careerName);

                // Find career info for styling
                const careerInfo = careers.find(c => c.name === careerName);

                // Construct the HTML to inject into the modal
                const contentHtml = `
                    <div class="grid grid-cols-1 xl:grid-cols-2 gap-12">
                        <!-- Left side: Growth Chart -->
                        <div class="stat-card p-8 rounded-2xl">
                            <h3 class="text-2xl font-bold text-white mb-6 text-center flex items-center justify-center gap-3">
                                <i class="fas fa-chart-line text-blue-400"></i>
                                Growth Trajectory
                            </h3>
                            <div class="relative h-80">
                                <canvas id="growthChart"></canvas>
                            </div>
                        </div>

                        <!-- Right side: Stats Grid -->
                        <div class="space-y-6">
                            <!-- Confidence Score -->
                            <div class="stat-card p-8 rounded-2xl">
                                <div class="flex items-center justify-between">
                                    <div>
                                        <p class="text-slate-400 text-sm font-medium mb-1">Market Confidence</p>
                                        <p class="text-4xl font-black text-transparent bg-clip-text bg-gradient-to-r ${careerInfo?.gradient}">${data.confidence}%</p>
                                    </div>
                                    <div class="w-16 h-16 rounded-2xl bg-gradient-to-br ${careerInfo?.gradient} flex items-center justify-center">
                                        <i class="fas fa-bullseye text-2xl text-white"></i>
                                    </div>
                                </div>
                            </div>
                            
                            <!-- Drivers and Challenges -->
                            <div class="grid grid-cols-1 gap-6">
                                <div class="stat-card p-6 rounded-2xl">
                                    <h3 class="text-lg font-bold text-green-400 mb-4 flex items-center gap-2">
                                        <i class="fas fa-rocket text-sm"></i>
                                        Growth Drivers
                                    </h3>
                                    <div class="space-y-3">
                                        ${data.keyDrivers.map(driver => `
                                            <div class="flex items-center gap-3 text-sm text-slate-300">
                                                <div class="w-2 h-2 rounded-full bg-green-400"></div>
                                                ${driver}
                                            </div>
                                        `).join('')}
                                    </div>
                                </div>
                                <div class="stat-card p-6 rounded-2xl">
                                    <h3 class="text-lg font-bold text-amber-400 mb-4 flex items-center gap-2">
                                        <i class="fas fa-exclamation-triangle text-sm"></i>
                                        Key Challenges
                                    </h3>
                                    <div class="space-y-3">
                                        ${data.challenges.map(challenge => `
                                            <div class="flex items-center gap-3 text-sm text-slate-300">
                                                <div class="w-2 h-2 rounded-full bg-amber-400"></div>
                                                ${challenge}
                                            </div>
                                        `).join('')}
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Timeline Overview -->
                    <div class="space-y-6">
                        <h3 class="text-3xl font-bold text-white text-center mb-8">Career Evolution Timeline</h3>
                        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
                            <div class="stat-card p-8 rounded-2xl relative overflow-hidden">
                                <div class="absolute top-0 right-0 w-20 h-20 bg-gradient-to-br from-slate-600 to-slate-700 rounded-full opacity-20 transform translate-x-6 -translate-y-6"></div>
                                <h4 class="font-bold text-xl text-slate-300 mb-4 flex items-center gap-3">
                                    <i class="fas fa-history text-slate-400"></i>
                                    Past
                                </h4>
                                <p class="text-slate-400 text-sm leading-relaxed">${data.past}</p>
                            </div>
                            <div class="stat-card p-8 rounded-2xl relative overflow-hidden border-2 border-blue-500/30">
                                <div class="absolute top-0 right-0 w-20 h-20 bg-gradient-to-br from-blue-600 to-blue-700 rounded-full opacity-20 transform translate-x-6 -translate-y-6"></div>
                                <h4 class="font-bold text-xl text-blue-300 mb-4 flex items-center gap-3">
                                    <i class="fas fa-clock text-blue-400"></i>
                                    Present
                                </h4>
                                <p class="text-slate-400 text-sm leading-relaxed">${data.present}</p>
                            </div>
                            <div class="stat-card p-8 rounded-2xl relative overflow-hidden">
                                <div class="absolute top-0 right-0 w-20 h-20 bg-gradient-to-br from-purple-600 to-purple-700 rounded-full opacity-20 transform translate-x-6 -translate-y-6"></div>
                                <h4 class="font-bold text-xl text-purple-300 mb-4 flex items-center gap-3">
                                    <i class="fas fa-crystal-ball text-purple-400"></i>
                                    Future
                                </h4>
                                <p class="text-slate-400 text-sm leading-relaxed">${data.future}</p>
                            </div>
                        </div>
                    </div>
                `;

                modalContent.innerHTML = contentHtml;
                showSection('modal-content');

                // Create the chart
                const ctx = document.getElementById('growthChart').getContext('2d');
                const gradient = ctx.createLinearGradient(0, 0, 0, 320);
                gradient.addColorStop(0, 'rgba(99, 102, 241, 0.8)');
                gradient.addColorStop(1, 'rgba(99, 102, 241, 0.1)');
                
                myChart = new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: ['Past', 'Present', 'Future'],
                        datasets: [{
                            label: 'Growth Score',
                            data: data.growthScores,
                            borderColor: '#6366f1',
                            backgroundColor: gradient,
                            fill: true,
                            tension: 0.4,
                            pointRadius: 8,
                            pointBackgroundColor: '#6366f1',
                            pointBorderColor: '#ffffff',
                            pointBorderWidth: 3,
                            pointHoverRadius: 12,
                            borderWidth: 4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false },
                            tooltip: {
                                backgroundColor: '#1e293b',
                                titleColor: '#ffffff',
                                bodyColor: '#e2e8f0',
                                borderColor: '#6366f1',
                                borderWidth: 2,
                                cornerRadius: 12,
                                padding: 16,
                                titleFont: { size: 16, weight: 'bold' },
                                bodyFont: { size: 14 },
                                callbacks: {
                                    label: function(context) {
                                        return `Growth Score: ${context.raw}%`;
                                    }
                                }
                            }
                        },
                        scales: {
                            y: {
                                beginAtZero: true,
                                max: 100,
                                grid: { color: '#475569', drawBorder: false },
                                ticks: { 
                                    color: '#94a3b8',
                                    font: { size: 12, weight: '500' },
                                    callback: function(value) {
                                        return value + '%';
                                    }
                                }
                            },
                            x: {
                                grid: { display: false },
                                ticks: { 
                                    color: '#94a3b8',
                                    font: { size: 12, weight: '500' }
                                }
                            }
                        },
                        interaction: {
                            intersect: false,
                            mode: 'index'
                        }
                    }
                });

            } catch (error) {
                console.error("Error generating career data:", error);
                errorMessageElem.textContent = "Failed to load career insights. Please try again.";
                showSection('error-state');
            }
        };

        // Event listeners
        careerGrid.addEventListener('click', handleCareerClick);
        closeModalBtn.addEventListener('click', () => {
            modal.classList.add('hidden');
            if (myChart) {
                myChart.destroy();
                myChart = null;
            }
        });
        
        retryBtn.addEventListener('click', () => {
            if (currentCareer) {
                const card = document.querySelector(`[data-career="${currentCareer}"]`);
                if (card) {
                    handleCareerClick({ target: card });
                }
            }
        });
        
        // Close modal on backdrop click
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.classList.add('hidden');
                if (myChart) {
                    myChart.destroy();
                    myChart = null;
                }
            }
        });
        
        // Initial rendering of cards
        document.addEventListener('DOMContentLoaded', () => {
            renderCareerCards();
        });

        // Add keyboard support
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && !modal.classList.contains('hidden')) {
                modal.classList.add('hidden');
                if (myChart) {
                    myChart.destroy();
                    myChart = null;
                }
            }
        });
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
    <title>High School Skill Assessment</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        .skill-card {
            transition: all 0.3s ease;
        }
        .skill-card:hover {
            transform: translateY(-5px);
        }
        .progress-bar {
            transition: width 0.5s ease;
        }
        .badge-animation {
            animation: bounce 0.5s ease-in-out;
        }
        @keyframes bounce {
            0%, 20%, 50%, 80%, 100% { transform: translateY(0); }
            40% { transform: translateY(-10px); }
            60% { transform: translateY(-5px); }
        }
        .question-card {
            animation: fadeInSlide 0.5s ease-out;
        }
        @keyframes fadeInSlide {
            from { opacity: 0; transform: translateX(20px); }
            to { opacity: 1; transform: translateX(0); }
        }
        .pulse-glow {
            animation: pulseGlow 2s infinite;
        }
        @keyframes pulseGlow {
            0% { box-shadow: 0 0 5px rgba(99, 102, 241, 0.5); }
            50% { box-shadow: 0 0 20px rgba(99, 102, 241, 0.8), 0 0 30px rgba(99, 102, 241, 0.6); }
            100% { box-shadow: 0 0 5px rgba(99, 102, 241, 0.5); }
        }
        .streak-fire {
            animation: fire 1s ease-in-out infinite alternate;
        }
        @keyframes fire {
            0% { transform: rotate(-2deg) scale(1); }
            100% { transform: rotate(2deg) scale(1.1); }
        }
        .celebration {
            animation: celebrate 0.6s ease-in-out;
        }
        @keyframes celebrate {
            0% { transform: scale(1) rotate(0deg); }
            25% { transform: scale(1.1) rotate(-5deg); }
            50% { transform: scale(1.2) rotate(5deg); }
            75% { transform: scale(1.1) rotate(-2deg); }
            100% { transform: scale(1) rotate(0deg); }
        }
        .floating-hearts {
            position: fixed;
            pointer-events: none;
            animation: floatUp 3s linear;
        }
        @keyframes floatUp {
            0% { opacity: 1; transform: translateY(0); }
            100% { opacity: 0; transform: translateY(-100px); }
        }
        .level-up {
            animation: levelUp 1s ease-out;
        }
        @keyframes levelUp {
            0% { transform: scale(0.8); opacity: 0; }
            50% { transform: scale(1.2); opacity: 1; }
            100% { transform: scale(1); opacity: 1; }
        }
        .motivational-shake {
            animation: motivationalShake 0.5s ease-in-out;
        }
        @keyframes motivationalShake {
            0%, 100% { transform: translateX(0); }
            25% { transform: translateX(-5px); }
            75% { transform: translateX(5px); }
        }
    </style>
</head>
<body class="bg-gradient-to-br from-blue-50 to-indigo-100 min-h-screen">
    <!-- Header -->
    <header class="bg-white shadow-lg">
        <div class="container mx-auto px-6 py-4">
            <div class="flex justify-between items-center">
                <h1 class="text-3xl font-bold text-indigo-600">
                    <i class="fas fa-graduation-cap mr-2"></i>
                    Skill Assessment Hub
                </h1>
                <div class="flex items-center space-x-4">
                    <!-- Streak Counter -->
                    <div class="bg-orange-100 px-4 py-2 rounded-full" id="streakContainer" style="display: none;">
                        <i class="fas fa-fire text-orange-600 streak-fire"></i>
                        <span class="text-orange-800 font-semibold ml-1" id="streakCount">0 Streak</span>
                    </div>
                    <!-- Level Display -->
                    <div class="bg-purple-100 px-4 py-2 rounded-full">
                        <i class="fas fa-star text-purple-600"></i>
                        <span class="text-purple-800 font-semibold ml-1" id="levelDisplay">Level 1</span>
                    </div>
                    <!-- Points -->
                    <div class="bg-yellow-100 px-4 py-2 rounded-full">
                        <i class="fas fa-coins text-yellow-600"></i>
                        <span class="text-yellow-800 font-semibold ml-1" id="totalPoints">0 Points</span>
                    </div>
                    <!-- Badges -->
                    <div class="bg-green-100 px-4 py-2 rounded-full">
                        <i class="fas fa-trophy text-green-600"></i>
                        <span class="text-green-800 font-semibold ml-1" id="badgeCount">0 Badges</span>
                    </div>
                </div>
            </div>
        </div>
    </header>

    <!-- Main Content -->
    <main class="container mx-auto px-6 py-8">
        <!-- Welcome Screen -->
        <div id="welcomeScreen" class="text-center">
            <div class="bg-white rounded-xl shadow-xl p-8 max-w-4xl mx-auto">
                <div class="text-6xl mb-6 pulse-glow">🎓</div>
                <h2 class="text-4xl font-bold text-gray-800 mb-4">Ready to Discover Your Superpowers? 🚀</h2>
                <p class="text-lg text-gray-600 mb-6">
                    Hey future leader! 👋 You've just graduated high school and the world is your oyster! 
                    This fun assessment will help you discover your unique strengths and unlock your potential.
                </p>
                
                <!-- Motivational Stats -->
                <div class="grid md:grid-cols-3 gap-4 mb-8">
                    <div class="bg-gradient-to-r from-blue-500 to-blue-600 text-white p-4 rounded-lg">
                        <div class="text-2xl mb-2">🎯</div>
                        <div class="font-bold">25 Fun Challenges</div>
                        <div class="text-sm opacity-90">Across 5 skill areas</div>
                    </div>
                    <div class="bg-gradient-to-r from-green-500 to-green-600 text-white p-4 rounded-lg">
                        <div class="text-2xl mb-2">🏆</div>
                        <div class="font-bold">9 Badges to Unlock</div>
                        <div class="text-sm opacity-90">Show off your achievements</div>
                    </div>
                    <div class="bg-gradient-to-r from-purple-500 to-purple-600 text-white p-4 rounded-lg">
                        <div class="text-2xl mb-2">💡</div>
                        <div class="font-bold">Personalized Results</div>
                        <div class="text-sm opacity-90">Career recommendations</div>
                    </div>
                </div>
                
                <!-- What You'll Discover -->
                <div class="mb-8">
                    <h3 class="text-xl font-bold text-gray-800 mb-4">What You'll Discover About Yourself:</h3>
                    <div class="flex flex-wrap justify-center gap-3">
                        <span class="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm">🧮 Math Skills</span>
                        <span class="bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm">🔬 Science Aptitude</span>
                        <span class="bg-purple-100 text-purple-800 px-3 py-1 rounded-full text-sm">📚 Language Mastery</span>
                        <span class="bg-red-100 text-red-800 px-3 py-1 rounded-full text-sm">🧠 Critical Thinking</span>
                        <span class="bg-yellow-100 text-yellow-800 px-3 py-1 rounded-full text-sm">🎨 Creativity Level</span>
                    </div>
                </div>
                
                <button onclick="startAssessment()" class="bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 text-white px-8 py-4 rounded-lg text-xl font-semibold transition-all transform hover:scale-105 pulse-glow">
                    <i class="fas fa-rocket mr-2"></i>
                    Let's Discover Your Potential!
                </button>
                
                <p class="text-sm text-gray-500 mt-4">⏱️ Takes about 10-15 minutes • 🎮 Fun & Interactive • 📊 Instant Results</p>
            </div>
        </div>

        <!-- Assessment Screen -->
        <div id="assessmentScreen" class="hidden">
            <!-- Enhanced Progress Bar -->
            <div class="bg-white rounded-lg shadow-lg p-6 mb-6">
                <div class="flex justify-between items-center mb-2">
                    <h3 class="text-lg font-semibold text-gray-700">🎮 Your Adventure Progress</h3>
                    <div class="flex items-center space-x-4">
                        <span class="text-sm text-gray-500" id="progressText">0/25 Questions</span>
                        <div class="bg-blue-100 px-3 py-1 rounded-full">
                            <span class="text-blue-800 text-sm font-semibold" id="percentageComplete">0%</span>
                        </div>
                    </div>
                </div>
                <div class="bg-gray-200 rounded-full h-4 relative overflow-hidden">
                    <div id="progressBar" class="progress-bar bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 h-4 rounded-full relative" style="width: 0%">
                        <div class="absolute inset-0 bg-white opacity-30 rounded-full animate-pulse"></div>
                    </div>
                </div>
                <div class="mt-3 flex justify-between text-sm text-gray-600">
                    <span class="flex items-center"><span class="text-blue-500 mr-1">🧮</span>Math</span>
                    <span class="flex items-center"><span class="text-green-500 mr-1">🔬</span>Science</span>
                    <span class="flex items-center"><span class="text-purple-500 mr-1">📚</span>Language</span>
                    <span class="flex items-center"><span class="text-red-500 mr-1">🧠</span>Thinking</span>
                    <span class="flex items-center"><span class="text-yellow-500 mr-1">🎨</span>Creative</span>
                </div>
                
                <!-- Motivational Messages -->
                <div id="motivationalMessage" class="mt-4 text-center text-sm text-indigo-600 font-medium" style="display: none;"></div>
            </div>
            
            <!-- Live Stats Display -->
            <div class="grid md:grid-cols-4 gap-4 mb-6">
                <div class="bg-gradient-to-r from-green-400 to-green-500 text-white p-4 rounded-lg text-center">
                    <div class="text-2xl font-bold" id="correctAnswers">0</div>
                    <div class="text-sm opacity-90">✅ Correct</div>
                </div>
                <div class="bg-gradient-to-r from-yellow-400 to-yellow-500 text-white p-4 rounded-lg text-center">
                    <div class="text-2xl font-bold" id="currentStreak">0</div>
                    <div class="text-sm opacity-90">🔥 Streak</div>
                </div>
                <div class="bg-gradient-to-r from-blue-400 to-blue-500 text-white p-4 rounded-lg text-center">
                    <div class="text-2xl font-bold" id="timeElapsed">0:00</div>
                    <div class="text-sm opacity-90">⏱️ Time</div>
                </div>
                <div class="bg-gradient-to-r from-purple-400 to-purple-500 text-white p-4 rounded-lg text-center">
                    <div class="text-2xl font-bold" id="currentLevel">1</div>
                    <div class="text-sm opacity-90">⭐ Level</div>
                </div>
            </div>

            <!-- Enhanced Question Card -->
            <div id="questionCard" class="bg-white rounded-xl shadow-xl p-8 mb-6 question-card">
                <div class="flex justify-between items-start mb-6">
                    <div>
                        <div class="bg-indigo-100 text-indigo-800 px-3 py-1 rounded-full text-sm font-medium mb-2" id="categoryBadge">
                            Mathematics
                        </div>
                        <h3 class="text-2xl font-bold text-gray-800" id="questionTitle">Question Loading...</h3>
                        <div class="flex items-center mt-2 space-x-2">
                            <div id="difficultyIndicator" class="flex items-center space-x-1">
                                <!-- Difficulty stars will be added dynamically -->
                            </div>
                            <span id="difficultyText" class="text-sm text-gray-500"></span>
                        </div>
                    </div>
                    <div class="text-right">
                        <div class="text-sm text-gray-500">💰 Points Available</div>
                        <div class="text-3xl font-bold text-yellow-600" id="questionPoints">+10</div>
                        <div class="text-xs text-gray-400 mt-1" id="bonusPoints" style="display: none;">🎯 Streak Bonus!</div>
                    </div>
                </div>
                
                <p class="text-lg text-gray-700 mb-6" id="questionText">
                    Loading question...
                </p>

                <div id="optionsContainer" class="space-y-3">
                    <!-- Options will be dynamically generated -->
                </div>

                <div class="mt-8 flex justify-between">
                    <button onclick="previousQuestion()" id="prevBtn" class="bg-gray-300 hover:bg-gray-400 text-gray-700 px-6 py-3 rounded-lg font-semibold transition-colors disabled:opacity-50" disabled>
                        <i class="fas fa-arrow-left mr-2"></i>
                        Previous
                    </button>
                    <button onclick="nextQuestion()" id="nextBtn" class="bg-indigo-600 hover:bg-indigo-700 text-white px-6 py-3 rounded-lg font-semibold transition-colors disabled:opacity-50" disabled>
                        Next
                        <i class="fas fa-arrow-right ml-2"></i>
                    </button>
                </div>
            </div>

            <!-- Enhanced Badges & Achievements -->
            <div id="badgesContainer" class="bg-white rounded-lg shadow-lg p-6">
                <h4 class="text-lg font-semibold text-gray-700 mb-4">
                    <i class="fas fa-medal mr-2 text-yellow-500"></i>
                    Your Achievements 🏆
                </h4>
                <div id="badgesList" class="flex flex-wrap gap-3 mb-4">
                    <!-- Badges will be added dynamically -->
                </div>
                
                <!-- Achievement Progress -->
                <div class="border-t pt-4">
                    <h5 class="text-sm font-semibold text-gray-600 mb-3">🎯 Next Achievement:</h5>
                    <div id="nextAchievement" class="bg-gray-50 p-3 rounded-lg">
                        <div class="flex justify-between items-center mb-2">
                            <span class="text-sm font-medium text-gray-700" id="nextBadgeName">Getting Started</span>
                            <span class="text-xs text-gray-500" id="nextBadgeProgress">0/1</span>
                        </div>
                        <div class="bg-gray-200 rounded-full h-2">
                            <div id="nextBadgeBar" class="bg-gradient-to-r from-yellow-400 to-yellow-500 h-2 rounded-full" style="width: 0%"></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Results Screen -->
        <div id="resultsScreen" class="hidden">
            <div class="bg-white rounded-xl shadow-xl p-8">
                <div class="text-center mb-8">
                    <div class="text-6xl mb-4">🎉</div>
                    <h2 class="text-4xl font-bold text-gray-800 mb-2">Assessment Complete!</h2>
                    <p class="text-lg text-gray-600">Here are your personalized results and recommendations</p>
                </div>

                <!-- Score Summary -->
                <div class="grid md:grid-cols-3 gap-6 mb-8">
                    <div class="bg-gradient-to-r from-blue-500 to-blue-600 text-white p-6 rounded-lg text-center">
                        <i class="fas fa-star text-3xl mb-2"></i>
                        <div class="text-2xl font-bold" id="finalScore">0</div>
                        <div class="text-sm opacity-90">Total Score</div>
                    </div>
                    <div class="bg-gradient-to-r from-green-500 to-green-600 text-white p-6 rounded-lg text-center">
                        <i class="fas fa-trophy text-3xl mb-2"></i>
                        <div class="text-2xl font-bold" id="finalBadges">0</div>
                        <div class="text-sm opacity-90">Badges Earned</div>
                    </div>
                    <div class="bg-gradient-to-r from-purple-500 to-purple-600 text-white p-6 rounded-lg text-center">
                        <i class="fas fa-percentage text-3xl mb-2"></i>
                        <div class="text-2xl font-bold" id="finalPercentage">0%</div>
                        <div class="text-sm opacity-90">Overall Performance</div>
                    </div>
                </div>

                <!-- Skill Breakdown -->
                <div class="mb-8">
                    <h3 class="text-2xl font-bold text-gray-800 mb-6">Your Skill Profile</h3>
                    <div id="skillBreakdown" class="space-y-4">
                        <!-- Skill bars will be generated dynamically -->
                    </div>
                </div>

                <!-- Recommendations -->
                <div class="mb-8">
                    <h3 class="text-2xl font-bold text-gray-800 mb-6">Personalized Recommendations</h3>
                    <div id="recommendationsContainer" class="space-y-4">
                        <!-- Recommendations will be generated dynamically -->
                    </div>
                </div>

                <!-- Action Buttons -->
                <div class="flex flex-wrap gap-4 justify-center">
                    <button onclick="downloadResults()" class="bg-green-600 hover:bg-green-700 text-white px-6 py-3 rounded-lg font-semibold transition-colors">
                        <i class="fas fa-download mr-2"></i>
                        Download Results
                    </button>
                    <button onclick="shareResults()" class="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg font-semibold transition-colors">
                        <i class="fas fa-share mr-2"></i>
                        Share Results
                    </button>
                    <button onclick="retakeAssessment()" class="bg-indigo-600 hover:bg-indigo-700 text-white px-6 py-3 rounded-lg font-semibold transition-colors">
                        <i class="fas fa-redo mr-2"></i>
                        Retake Assessment
                    </button>
                </div>
            </div>
        </div>
    </main>

    <!-- Share Modal -->
    <div id="shareModal" class="fixed inset-0 bg-black bg-opacity-50 hidden items-center justify-center z-50">
        <div class="bg-white rounded-xl p-8 max-w-md w-full mx-4">
            <h3 class="text-2xl font-bold text-gray-800 mb-4">Share Your Results</h3>
            <p class="text-gray-600 mb-6">Share your assessment results with friends, family, or potential employers!</p>
            
            <div class="space-y-3">
                <button onclick="shareToSocial('twitter')" class="w-full bg-blue-400 hover:bg-blue-500 text-white py-3 rounded-lg transition-colors">
                    <i class="fab fa-twitter mr-2"></i>
                    Share on Twitter
                </button>
                <button onclick="shareToSocial('facebook')" class="w-full bg-blue-600 hover:bg-blue-700 text-white py-3 rounded-lg transition-colors">
                    <i class="fab fa-facebook mr-2"></i>
                    Share on Facebook
                </button>
                <button onclick="shareToSocial('linkedin')" class="w-full bg-blue-700 hover:bg-blue-800 text-white py-3 rounded-lg transition-colors">
                    <i class="fab fa-linkedin mr-2"></i>
                    Share on LinkedIn
                </button>
                <button onclick="copyShareLink()" class="w-full bg-gray-600 hover:bg-gray-700 text-white py-3 rounded-lg transition-colors">
                    <i class="fas fa-link mr-2"></i>
                    Copy Share Link
                </button>
            </div>
            
            <button onclick="closeShareModal()" class="w-full mt-4 bg-gray-300 hover:bg-gray-400 text-gray-700 py-3 rounded-lg transition-colors">
                Close
            </button>
        </div>
    </div>

    <script src="{{ url_for('static', filename='js/skill_assessment.js') }}"></script>
</body>
</html>
"""
EXAMS_HTML="""
<!DOCTYPE html>
<html lang="en" class="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Post-12th Government Exams</title>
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
        .bg-custom-gradient {
            background-image: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        .tab-btn {
            @apply px-6 py-3 rounded-t-lg font-semibold text-gray-600 dark:text-gray-300 transition-colors duration-200 ease-in-out;
        }
        .tab-btn.active {
            @apply text-white bg-custom-gradient;
        }
        .card {
            @apply bg-white dark:bg-gray-800 p-6 rounded-xl shadow-lg transition-colors duration-200;
        }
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
        .button-pulse {
            animation: pulse 1.5s infinite;
        }
        @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(118, 75, 162, 0.7); }
            70% { box-shadow: 0 0 0 10px rgba(118, 75, 162, 0); }
            100% { box-shadow: 0 0 0 0 rgba(118, 75, 162, 0); }
        }
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
        }
        .modal-content {
            background-color: #fefefe;
            margin: 5% auto;
            padding: 20px;
            border-radius: 10px;
            width: 90%;
            max-width: 600px;
            max-height: 80vh;
            overflow-y: auto;
        }
        .dark .modal-content {
            background-color: #374151;
            color: #e5e7eb;
        }
        .close {
            color: #aaa;
            float: right;
            font-size: 28px;
            font-weight: bold;
            cursor: pointer;
        }
        .close:hover {
            color: #000;
        }
        .dark .close:hover {
            color: #fff;
        }
        .notification-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 5px;
            margin-bottom: 10px;
        }
        .dark .notification-item {
            border-color: #4a5568;
        }
    </style>
</head>
<body class="bg-gray-100 dark:bg-gray-900 transition-colors duration-200 min-h-screen p-8">

    <div class="max-w-7xl mx-auto">
        <!-- Header -->
        <header class="flex justify-between items-center mb-8">
            <h1 class="text-3xl font-extrabold text-gray-800 dark:text-white">Post-12th Government Exams Hub</h1>
            <div class="flex items-center space-x-4">
                <div id="theme-toggle" class="toggle-container">
                    <div class="toggle-ball"></div>
                </div>
                <i id="theme-icon" class="fas fa-sun text-xl text-yellow-500 dark:text-gray-400"></i>
            </div>
        </header>

        <!-- Career Field Tabs -->
        <div class="flex flex-wrap border-b border-gray-200 dark:border-gray-700 mb-6 gap-4">
            <button class="tab-btn active" data-career="general">General Govt Exams</button>
            <button class="tab-btn" data-career="engineering">Engineering</button>
            <button class="tab-btn" data-career="medical">Medical</button>
            <button class="tab-btn" data-career="arts_humanities">Arts & Humanities</button>
            <button class="tab-btn" data-career="commerce_finance">Commerce & Finance</button>
            <button class="tab-btn" data-career="law">Law</button>
            <button class="tab-btn" data-career="pure_science">Pure Science</button>
        </div>

        <!-- Main Content Container -->
        <div id="content-container" class="grid grid-cols-1 lg:grid-cols-3 gap-6">

            <!-- Exams List & Calendar Section -->
            <div class="lg:col-span-2 space-y-6">
                <!-- Available Entrance Exams Card -->
                <div class="card">
                    <div class="flex items-center mb-4">
                        <i class="fas fa-list-ol text-xl text-purple-600 mr-3"></i>
                        <h2 class="text-xl font-bold text-gray-800 dark:text-white">Available Entrance Exams</h2>
                    </div>
                    <ul id="exams-list" class="list-none space-y-4">
                        <!-- Exams will be dynamically inserted here -->
                    </ul>
                </div>

                <!-- Preparation Strategies Card -->
                <div class="card">
                    <div class="flex items-center mb-4">
                        <i class="fas fa-lightbulb text-xl text-yellow-600 mr-3"></i>
                        <h2 class="text-xl font-bold text-gray-800 dark:text-white">Preparation Strategies</h2>
                    </div>
                    <ul id="prep-ideas-list" class="list-disc list-inside space-y-2 text-gray-600 dark:text-gray-400">
                        <!-- Ideas will be dynamically inserted here -->
                    </ul>
                    <div class="mt-4 text-center">
                        <button id="generate-ideas-btn" class="text-sm font-medium text-purple-600 dark:text-purple-400 hover:underline">
                            Generate more personalized study tips with AI
                        </button>
                        <div id="ideas-loader" class="loader mx-auto mt-2 hidden"></div>
                    </div>
                </div>
            </div>

            <!-- Calendar & Advanced Tools Section -->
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
                    <div id="exam-dates-list" class="mt-4 text-sm text-gray-800 dark:text-white max-h-48 overflow-y-auto custom-scrollbar">
                        <h3 class="font-semibold text-lg mb-2">Upcoming Exam Dates</h3>
                        <p class="text-gray-500">No events for this month.</p>
                        <!-- Upcoming exam dates will be dynamically inserted here -->
                    </div>
                </div>

                <!-- Advanced Study Tools Card -->
                <div class="card">
                    <div class="flex items-center mb-4">
                        <i class="fas fa-tools text-xl text-red-600 mr-3"></i>
                        <h2 class="text-xl font-bold text-gray-800 dark:text-white">Advanced Study Tools</h2>
                    </div>
                    <div class="flex flex-col space-y-4">
                        <button id="ai-study-plan-btn" class="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-full font-bold shadow-md transition-all duration-300 button-pulse">
                            <i class="fas fa-robot mr-2"></i>Generate AI Study Plan
                        </button>
                        <div id="ai-plan-loader" class="loader mx-auto mt-2 hidden"></div>
                        <a href="https://testbook.com/online-test-series/" target="_blank" class="block bg-green-600 hover:bg-green-700 text-white px-6 py-3 rounded-full font-bold text-center shadow-md transition-all duration-300">
                            <i class="fas fa-flask mr-2"></i>Access Mock Tests
                        </a>
                        <button id="notification-settings-btn" class="bg-yellow-600 hover:bg-yellow-700 text-white px-6 py-3 rounded-full font-bold shadow-md transition-all duration-300">
                            <i class="fas fa-bell mr-2"></i>Set Exam Reminders
                        </button>
                    </div>
                </div>
            </div>

        </div>
    </div>

    <!-- Modals -->
    <div id="study-plan-modal" class="modal">
        <div class="modal-content">
            <span class="close" data-modal="study-plan-modal">&times;</span>
            <h2 class="text-2xl font-bold mb-4">AI-Generated Study Plan</h2>
            <div id="study-plan-content"></div>
        </div>
    </div>

    <div id="notification-modal" class="modal">
        <div class="modal-content">
            <span class="close" data-modal="notification-modal">&times;</span>
            <h2 class="text-2xl font-bold mb-4">Set Exam Reminders</h2>
            <div id="notification-content">
                <div class="mb-4">
                    <label class="block text-sm font-medium mb-2">Select Exam:</label>
                    <select id="exam-select" class="w-full p-2 border rounded dark:bg-gray-700 dark:border-gray-600">
                        <option value="">Choose an exam...</option>
                    </select>
                </div>
                <div class="mb-4">
                    <label class="block text-sm font-medium mb-2">Reminder Date:</label>
                    <input type="date" id="reminder-date" class="w-full p-2 border rounded dark:bg-gray-700 dark:border-gray-600">
                </div>
                <div class="mb-4">
                    <label class="block text-sm font-medium mb-2">Reminder Time:</label>
                    <input type="time" id="reminder-time" class="w-full p-2 border rounded dark:bg-gray-700 dark:border-gray-600" value="09:00">
                </div>
                <button id="add-reminder-btn" class="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">Add Reminder</button>
                
                <div class="mt-6">
                    <h3 class="text-lg font-semibold mb-3">Your Reminders:</h3>
                    <div id="reminders-list">
                        <p class="text-gray-500">No reminders set yet.</p>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        // Comprehensive data for each career field with extensive entrance exams
        const examsData = {
            general: {
                exams: [
                    { name: "SSC CHSL (10+2 Level)", link: "https://ssc.nic.in/", eligibility: "12th Pass", desc: "For various government ministries, departments, and offices (Clerk, Data Entry Operator, Postal Assistant)." },
                    { name: "SSC MTS (Multi-Tasking Staff)", link: "https://ssc.nic.in/", eligibility: "10th Pass (12th preferred)", desc: "For general duty in central government ministries/departments." },
                    { name: "SSC GD Constable", link: "https://ssc.nic.in/", eligibility: "10th Pass", desc: "For recruitment in CISF, BSF, CRPF, SSB, ITBP, Assam Rifles, and NIA." },
                    { name: "Indian Railways Group D", link: "https://indianrailways.gov.in/", eligibility: "10th Pass or ITI", desc: "Various positions in Indian Railways (Track Maintainer, Helper, Porter)." },
                    { name: "Indian Railways NTPC", link: "https://indianrailways.gov.in/", eligibility: "12th Pass/Graduate", desc: "Non-Technical Popular Categories in Indian Railways." },
                    { name: "CISF Constable", link: "https://cisf.gov.in/", eligibility: "10th Pass with ITI/12th Pass", desc: "Constable positions in Central Industrial Security Force." },
                    { name: "Delhi Police Constable", link: "https://delhipolice.gov.in/", eligibility: "10th Pass", desc: "Constable recruitment for Delhi Police." },
                    { name: "UP Police Constable", link: "https://uppbpb.gov.in/", eligibility: "12th Pass", desc: "Constable recruitment for Uttar Pradesh Police." },
                    { name: "CAPF Assistant Commandant", link: "https://upsc.gov.in/", eligibility: "Bachelor's Degree", desc: "Officer level recruitment for Central Armed Police Forces." },
                    { name: "CDS (Combined Defence Services)", link: "https://upsc.gov.in/", eligibility: "Bachelor's Degree", desc: "For officer training in Indian Army, Navy, and Air Force." },
                    { name: "AFCAT (Air Force Common Admission Test)", link: "https://afcat.cdac.in/", eligibility: "Bachelor's Degree", desc: "For Flying Branch, Ground Duty Technical and Non-Technical branches." },
                    { name: "NDA (National Defence Academy)", link: "https://upsc.gov.in/", eligibility: "12th Pass", desc: "For training as officers in Army, Navy, and Air Force." },
                    { name: "Indian Coast Guard Navik", link: "https://joinindiancoastguard.gov.in/", eligibility: "12th Pass with Maths & Physics", desc: "For various technical positions in Indian Coast Guard." },
                    { name: "CRPF Constable", link: "https://crpf.gov.in/", eligibility: "10th Pass", desc: "Constable recruitment for Central Reserve Police Force." },
                    { name: "BSF Constable", link: "https://bsf.gov.in/", eligibility: "10th Pass", desc: "Border Security Force constable recruitment." }
                ],
                dates: [
                    { month: 9, day: 1, event: "SSC CHSL Application Start" },
                    { month: 10, day: 15, event: "SSC MTS Exam Phase 1" },
                    { month: 11, day: 20, event: "Railway NTPC Application" },
                    { month: 12, day: 5, event: "CISF Constable Exam" },
                    { month: 1, day: 10, event: "Delhi Police Constable Exam" },
                    { month: 2, day: 15, event: "NDA Written Exam" },
                ],
                prepIdeas: [
                    "Focus on General Intelligence & Reasoning, General Awareness, Quantitative Aptitude, and English Comprehension.",
                    "Practice previous year's papers for at least 3-4 years to understand exam patterns.",
                    "Improve typing speed (minimum 35 WPM) for clerical positions.",
                    "Stay updated with current affairs, especially government schemes and policies.",
                    "Develop strong mathematical fundamentals for quantitative sections."
                ]
            },
            engineering: {
                exams: [
                    { name: "JEE Main", link: "https://jeemain.nta.nic.in/", eligibility: "12th Pass with PCM (75% for general)", desc: "Primary entrance for NITs, IIITs, GFTIs and other engineering colleges." },
                    { name: "JEE Advanced", link: "https://jeeadv.ac.in/", eligibility: "Qualify JEE Main with top ranks", desc: "For admission to IITs and ISM Dhanbad." },
                    { name: "BITSAT", link: "https://www.bitsadmission.com/", eligibility: "12th Pass with PCM (75%)", desc: "For B.E., B.Pharm., and M.Sc. programs at BITS Pilani campuses." },
                    { name: "VITEEE", link: "https://viteee.vit.ac.in/", eligibility: "12th Pass with PCM (60%)", desc: "For B.Tech admissions at VIT campuses." },
                    { name: "SRMJEEE", link: "https://www.srmist.edu.in/", eligibility: "12th Pass with PCM", desc: "For engineering admissions at SRM University." },
                    { name: "COMEDK UGET", link: "https://www.comedk.org/", eligibility: "12th Pass with PCM", desc: "For engineering colleges in Karnataka." },
                    { name: "MHT CET", link: "https://cetcell.mahacet.org/", eligibility: "12th Pass with PCM", desc: "For engineering and pharmacy admissions in Maharashtra." },
                    { name: "KCET", link: "https://kea.kar.nic.in/", eligibility: "12th Pass with PCM", desc: "Karnataka Common Entrance Test for engineering." },
                    { name: "TS EAMCET", link: "https://eamcet.tsche.ac.in/", eligibility: "12th Pass with PCM", desc: "For engineering and medical admissions in Telangana." },
                    { name: "AP EAMCET", link: "https://apeamcet.nic.in/", eligibility: "12th Pass with PCM", desc: "For engineering admissions in Andhra Pradesh." },
                    { name: "WBJEE", link: "https://wbjeeb.nic.in/", eligibility: "12th Pass with PCM", desc: "West Bengal Joint Entrance Examination." },
                    { name: "OJEE", link: "https://ojee.nic.in/", eligibility: "12th Pass with PCM", desc: "Odisha Joint Entrance Examination." },
                    { name: "KEAM", link: "https://cee.kerala.gov.in/", eligibility: "12th Pass with PCM", desc: "Kerala Engineering Architecture Medical Examination." },
                    { name: "GUJCET", link: "https://gseb.org/", eligibility: "12th Pass with PCM", desc: "Gujarat Common Entrance Test." },
                    { name: "UPSEE", link: "https://upsee.nic.in/", eligibility: "12th Pass with PCM", desc: "Uttar Pradesh State Entrance Examination." }
                ],
                dates: [
                    { month: 11, day: 20, event: "JEE Main Session 1 Registration" },
                    { month: 1, day: 25, event: "JEE Main Session 1 Exam" },
                    { month: 3, day: 15, event: "BITSAT Application Start" },
                    { month: 4, day: 20, event: "VITEEE Exam" },
                    { month: 5, day: 10, event: "MHT CET Exam" },
                    { month: 5, day: 20, event: "JEE Advanced Exam" },
                ],
                prepIdeas: [
                    "Master NCERT textbooks thoroughly for Physics, Chemistry, and Mathematics.",
                    "Solve advanced reference books like HC Verma, IE Irodov for Physics.",
                    "Practice numerical problems daily to improve calculation speed and accuracy.",
                    "Take regular mock tests to improve time management and identify weak areas.",
                    "Focus on conceptual clarity rather than rote memorization.",
                    "Create formula sheets for quick revision before exams."
                ]
            },
            medical: {
                exams: [
                    { name: "NEET UG", link: "https://neet.nta.nic.in/", eligibility: "12th Pass with PCB (50% for general)", desc: "For MBBS/BDS/AYUSH courses across India." },
                    { name: "AIIMS B.Sc. Nursing", link: "https://www.aiimsexams.ac.in/", eligibility: "12th Pass with PCB (50%)", desc: "For B.Sc. Nursing at AIIMS institutions." },
                    { name: "JIPMER", link: "https://jipmer.edu.in/", eligibility: "12th Pass with PCB", desc: "For MBBS at JIPMER Puducherry and Karaikal." },
                    { name: "AIIMS MBBS", link: "https://www.aiimsexams.ac.in/", eligibility: "12th Pass with PCB", desc: "For MBBS at AIIMS institutions (now through NEET)." },
                    { name: "BHU B.Sc. (Hons.) Biology", link: "https://bhu.ac.in/", eligibility: "12th Pass with PCB", desc: "For B.Sc. courses at Banaras Hindu University." },
                    { name: "JMI B.Sc. (Hons.)", link: "https://jmi.ac.in/", eligibility: "12th Pass with PCB", desc: "For B.Sc. courses at Jamia Millia Islamia." },
                    { name: "AMU MBBS", link: "https://www.amucontrollerexams.com/", eligibility: "12th Pass with PCB", desc: "For MBBS at Aligarh Muslim University." },
                    { name: "Manipal B.Tech", link: "https://manipal.edu/", eligibility: "12th Pass with PCB/PCM", desc: "For various undergraduate courses at Manipal." },
                    { name: "KIITEE", link: "https://kiitee.kiit.ac.in/", eligibility: "12th Pass with PCB", desc: "For biotechnology and life sciences at KIIT." },
                    { name: "SAAT", link: "https://www.saat.ac.in/", eligibility: "12th Pass with PCB", desc: "Siksha 'O' Anusandhan Admission Test." },
                    { name: "COMEDK UGET (Medical)", link: "https://www.comedk.org/", eligibility: "12th Pass with PCB", desc: "For medical courses in Karnataka." },
                    { name: "Karnataka NEET", link: "https://kea.kar.nic.in/", eligibility: "NEET qualified", desc: "State quota MBBS/BDS admissions in Karnataka." },
                    { name: "GPAT", link: "https://gpat.nta.nic.in/", eligibility: "B.Pharm degree", desc: "Graduate Pharmacy Aptitude Test for M.Pharm." }
                ],
                dates: [
                    { month: 12, day: 1, event: "NEET UG Registration Start" },
                    { month: 5, day: 5, event: "NEET UG Exam" },
                    { month: 3, day: 20, event: "AIIMS Nursing Application" },
                    { month: 4, day: 15, event: "JIPMER Application Start" },
                    { month: 6, day: 10, event: "NEET UG Result" },
                ],
                prepIdeas: [
                    "Prioritize Biology (Botany & Zoology) as it carries 50% weightage in NEET.",
                    "Study NCERT textbooks line by line, especially for Biology.",
                    "Practice diagram-based questions and labeling extensively.",
                    "Create detailed notes for quick revision of biological processes.",
                    "Solve previous years' NEET papers and analyze question patterns.",
                    "Focus on human physiology and plant biology as they are heavily tested."
                ]
            },
            arts_humanities: {
                exams: [
                    { name: "CUET (UG) - Arts/Humanities", link: "https://cuet.samarth.ac.in/", eligibility: "12th Pass", desc: "For BA, BFA, B.Voc. in Central Universities." },
                    { name: "BHU UET", link: "https://bhu.ac.in/", eligibility: "12th Pass", desc: "For various undergraduate courses at BHU." },
                    { name: "JMI Entrance Test", link: "https://jmi.ac.in/", eligibility: "12th Pass", desc: "For BA/B.A.(Hons) at Jamia Millia Islamia." },
                    { name: "DU JAT", link: "https://du.ac.in/", eligibility: "12th Pass", desc: "Joint Admission Test for BMS/BBA(FIA)/BBE at Delhi University." },
                    { name: "AUEET", link: "https://www.andhrauniversity.edu.in/", eligibility: "12th Pass", desc: "Andhra University Engineering Entrance Test." },
                    { name: "IPU CET", link: "https://ipu.ac.in/", eligibility: "12th Pass", desc: "For BA/BBA/BCA/B.Sc. at Guru Gobind Singh Indraprastha University." },
                    { name: "NPAT", link: "https://www.npat.in/", eligibility: "12th Pass", desc: "NMIMS Programs After Twelfth for various UG courses." },
                    { name: "CHRIST University Entrance", link: "https://christuniversity.in/", eligibility: "12th Pass", desc: "For various UG programs at CHRIST University." },
                    { name: "Symbiosis SET", link: "https://www.set-test.org/", eligibility: "12th Pass", desc: "For UG programs at Symbiosis International University." },
                    { name: "FLAME University Entrance", link: "https://www.flame.edu.in/", eligibility: "12th Pass", desc: "For liberal arts and management programs." },
                    { name: "NIFT Entrance Exam", link: "https://www.nift.ac.in/", eligibility: "12th Pass", desc: "For fashion design and technology courses." },
                    { name: "NID DAT", link: "https://www.nid.edu/", eligibility: "12th Pass", desc: "For Bachelor of Design at National Institute of Design." },
                    { name: "UCEED", link: "https://uceed.iitb.ac.in/", eligibility: "12th Pass", desc: "For B.Des at IIT Bombay, IIITDM Jabalpur." },
                    { name: "CEED", link: "https://ceed.iitb.ac.in/", eligibility: "Bachelor's degree", desc: "For M.Des at IITs and IISc." },
                    { name: "IIMC Entrance", link: "https://iimc.gov.in/", eligibility: "Bachelor's degree", desc: "For journalism and mass communication courses." }
                ],
                dates: [
                    { month: 11, day: 10, event: "CUET UG Registration Start" },
                    { month: 12, day: 15, event: "BHU UET Application" },
                    { month: 1, day: 20, event: "NID DAT Prelims" },
                    { month: 2, day: 10, event: "UCEED Exam" },
                    { month: 3, day: 25, event: "NIFT Written Exam" },
                    { month: 5, day: 15, event: "CUET UG Exam" },
                ],
                prepIdeas: [
                    "Strengthen general knowledge, current affairs, and logical reasoning for entrance exams.",
                    "Develop strong reading comprehension and language skills.",
                    "Practice creative writing and critical thinking for humanities subjects.",
                    "For design courses, focus on sketching, observation, and design aptitude.",
                    "Build a diverse portfolio showcasing your creative work and interests.",
                    "Read extensively across different genres to improve analytical and writing skills."
                ]
            },
            commerce_finance: {
                exams: [
                    { name: "CUET (UG) - Commerce", link: "https://cuet.samarth.ac.in/", eligibility: "12th Pass", desc: "For B.Com, BBA, B.Voc. at Central Universities." },
                    { name: "IPMAT (IIM Indore)", link: "https://www.iimidr.ac.in/", eligibility: "12th Pass (60%)", desc: "5-year Integrated Programme in Management at IIM Indore." },
                    { name: "IPMAT (IIM Rohtak)", link: "https://www.iimrohtak.ac.in/", eligibility: "12th Pass (60%)", desc: "5-year Integrated Programme in Management at IIM Rohtak." },
                    { name: "JIPMAT", link: "https://jipmat.nta.nic.in/", eligibility: "12th Pass (60%)", desc: "For IPM at IIM Jammu and IIM Bodh Gaya." },
                    { name: "DU JAT", link: "https://du.ac.in/", eligibility: "12th Pass (60%)", desc: "For BMS/BBA(FIA)/BBE at Delhi University." },
                    { name: "BHU UET (Commerce)", link: "https://bhu.ac.in/", eligibility: "12th Pass", desc: "For B.Com (Hons), BBA at Banaras Hindu University." },
                    { name: "NPATEntrance", link: "https://www.npat.in/", eligibility: "12th Pass (50%)", desc: "For BBA, B.Com at NMIMS." },
                    { name: "SET (Commerce)", link: "https://www.set-test.org/", eligibility: "12th Pass", desc: "For BBA, B.Com at Symbiosis." },
                    { name: "CHRIST University Entrance", link: "https://christuniversity.in/", eligibility: "12th Pass", desc: "For BBA, B.Com, BCA at CHRIST University." },
                    { name: "AILET", link: "https://www.nludelhi.ac.in/", eligibility: "12th Pass (50%)", desc: "For BA LLB at National Law University Delhi." },
                    { name: "CLAT", link: "https://consortiumofnlus.ac.in/", eligibility: "12th Pass (50%)", desc: "For BA LLB at National Law Universities." },
                    { name: "LSAT India", link: "https://www.pearsonvue.co.in/lsat/", eligibility: "12th Pass", desc: "For law programs at participating institutions." },
                    { name: "IPU CET (BBA)", link: "https://ipu.ac.in/", eligibility: "12th Pass", desc: "For BBA at Guru Gobind Singh Indraprastha University." },
                    { name: "Pune University Entrance", link: "https://www.unipune.ac.in/", eligibility: "12th Pass", desc: "For various commerce programs." },
                    { name: "DUET", link: "https://du.ac.in/", eligibility: "12th Pass", desc: "Delhi University Entrance Test for various UG courses." }
                ],
                dates: [
                    { month: 11, day: 10, event: "CUET UG Registration" },
                    { month: 2, day: 20, event: "IPMAT Application Start" },
                    { month: 4, day: 25, event: "IPMAT Exam" },
                    { month: 5, day: 10, event: "JIPMAT Exam" },
                    { month: 5, day: 15, event: "CLAT Exam" },
                    { month: 6, day: 5, event: "DU JAT Exam" },
                ],
                prepIdeas: [
                    "Master quantitative aptitude, especially profit-loss, percentages, and data interpretation.",
                    "Stay updated with business news, economic policies, and current affairs.",
                    "Develop strong logical reasoning and verbal ability skills.",
                    "Practice case studies and scenario-based questions for management entrances.",
                    "Focus on basic accounting principles and business mathematics.",
                    "Improve English comprehension and writing skills for law entrances."
                ]
            },
            law: {
                exams: [
                    { name: "CLAT", link: "https://consortiumofnlus.ac.in/", eligibility: "12th Pass (45% for general)", desc: "For admission to 22 National Law Universities across India." },
                    { name: "AILET", link: "https://nludelhi.ac.in/", eligibility: "12th Pass (50% for general)", desc: "All India Law Entrance Test for NLU Delhi." },
                    { name: "LSAT India", link: "https://www.lsatindia.in/", eligibility: "12th Pass", desc: "For admission to participating law schools." },
                    { name: "SET Law", link: "https://www.symlaw.ac.in/", eligibility: "12th Pass", desc: "Symbiosis Entrance Test for law programs." },
                    { name: "BLAT", link: "https://www.bvplaw.ac.in/", eligibility: "12th Pass", desc: "Bharati Vidyapeeth Law Aptitude Test." },
                    { name: "ULSAT", link: "https://www.upes.ac.in/", eligibility: "12th Pass (50%)", desc: "University of Petroleum and Energy Studies Law." },
                    { name: "SLAT", link: "https://law.symbiosis.ac.in/", eligibility: "12th Pass", desc: "Symbiosis Law Admission Test." },
                    { name: "ILSAT", link: "https://www.ilnu.ac.in/", eligibility: "12th Pass", desc: "Indus Law School Admission Test." },
                    { name: "CUET", link: "https://cuet.samarth.ac.in/", eligibility: "12th Pass", desc: "For law courses in central universities." },
                    { name: "DU LLB", link: "https://du.ac.in/", eligibility: "Graduation", desc: "Delhi University 3-year LLB entrance." },
                    { name: "BHU UET", link: "https://bhu.ac.in/", eligibility: "12th Pass", desc: "Banaras Hindu University Law entrance." },
                    { name: "IPU CET Law", link: "https://ipu.ac.in/", eligibility: "12th Pass", desc: "Guru Gobind Singh Indraprastha University." },
                    { name: "MH CET Law", link: "https://cetcell.mahacet.org/", eligibility: "12th Pass", desc: "Maharashtra Common Entrance Test for Law." }
                ],
                dates: [
                    { month: 12, day: 15, event: "CLAT Registration Start" },
                    { month: 5, day: 12, event: "CLAT Exam" },
                    { month: 1, day: 10, event: "AILET Application Start" },
                    { month: 2, day: 15, event: "SET Law Registration" },
                    { month: 6, day: 15, event: "CLAT Results" },
                ],
                prepIdeas: [
                    "Focus on English comprehension and vocabulary building daily.",
                    "Practice logical reasoning puzzles and analytical questions regularly.",
                    "Study current affairs from past 1-2 years thoroughly.",
                    "Master basic mathematics and data interpretation concepts.",
                    "Read legal aptitude questions and understand legal principles.",
                    "Solve mock tests weekly to improve speed and accuracy."
                ]
            },
            pure_science: {
                exams: [
                    { name: "CUET (UG) - Science", link: "https://cuet.samarth.ac.in/", eligibility: "12th Pass with Science", desc: "For B.Sc. programs at Central Universities." },
                    { name: "NEST", link: "https://www.nestexam.in/", eligibility: "12th Pass with PCM (60%)", desc: "For integrated M.Sc. at NISER and UM-DAE CEBS." },
                    { name: "IISER Aptitude Test", link: "https://www.iiseradmission.in/", eligibility: "12th Pass with PCM/PCB (60%)", desc: "For BS-MS at Indian Institutes of Science Education and Research." },
                    { name: "KVPY", link: "https://kvpy.iisc.ac.in/", eligibility: "11th/12th/1st year (discontinued)", desc: "Kishore Vaigyanik Protsahan Yojana fellowship." },
                    { name: "JAM", link: "https://jam.iisc.ac.in/", eligibility: "Bachelor's degree", desc: "For M.Sc. at IITs and IISc." },
                    { name: "BHU UET (Science)", link: "https://bhu.ac.in/", eligibility: "12th Pass with Science", desc: "For B.Sc. (Hons) at Banaras Hindu University." },
                    { name: "JNU CEEB", link: "https://jnu.ac.in/", eligibility: "12th Pass", desc: "For B.Sc. at Jawaharlal Nehru University." },
                    { name: "DU B.Sc. Entrance", link: "https://du.ac.in/", eligibility: "12th Pass with Science", desc: "For B.Sc. (Hons) at University of Delhi." },
                    { name: "IPU CET (B.Sc.)", link: "https://ipu.ac.in/", eligibility: "12th Pass with Science", desc: "For B.Sc. programs at IP University." },
                    { name: "OUAT", link: "https://ouat.ac.in/", eligibility: "12th Pass with PCB", desc: "For agriculture and related courses in Odisha." },
                    { name: "ICAR AIEEA", link: "https://icar.org.in/", eligibility: "12th Pass with PCB", desc: "For agriculture, forestry, veterinary sciences." },
                    { name: "KEAM", link: "https://cee.kerala.gov.in/", eligibility: "12th Pass with PCM/PCB", desc: "For various science programs in Kerala." },
                    { name: "WBJEE", link: "https://wbjeeb.nic.in/", eligibility: "12th Pass with PCM", desc: "For engineering and pharmacy in West Bengal." },
                    { name: "BCECE", link: "https://bceceboard.bihar.gov.in/", eligibility: "12th Pass with PCM/PCB", desc: "For various courses in Bihar." },
                    { name: "COMEDK UGET", link: "https://www.comedk.org/", eligibility: "12th Pass with PCM", desc: "For engineering courses in Karnataka." }
                ],
                dates: [
                    { month: 11, day: 10, event: "CUET UG Registration" },
                    { month: 12, day: 20, event: "IISER Aptitude Test Application" },
                    { month: 5, day: 25, event: "NEST Exam" },
                    { month: 6, day: 15, event: "IISER Aptitude Test" },
                    { month: 5, day: 12, event: "JAM Exam" },
                    { month: 4, day: 18, event: "ICAR AIEEA Exam" },
                ],
                prepIdeas: [
                    "Build strong conceptual foundation in Physics, Chemistry, Mathematics, and Biology.",
                    "Focus on problem-solving techniques and numerical applications.",
                    "Study research methodology and scientific thinking for advanced programs.",
                    "Practice laboratory techniques and scientific experimentation.",
                    "Stay updated with latest scientific discoveries and research developments.",
                    "Develop analytical skills through regular practice of numerical problems."
                ]
            }
        };

        // Enhanced functionality
        let currentCareer = 'general';
        let reminders = JSON.parse(localStorage.getItem('examReminders')) || [];

        // DOM Elements
        const contentContainer = document.getElementById('content-container');
        const tabContainer = document.querySelector('.flex.flex-wrap');
        const examsListUl = document.getElementById('exams-list');
        const prepIdeasListUl = document.getElementById('prep-ideas-list');
        const calendarViewDiv = document.getElementById('calendar-view');
        const examDatesListDiv = document.getElementById('exam-dates-list');
        const generateIdeasBtn = document.getElementById('generate-ideas-btn');
        const ideasLoader = document.getElementById('ideas-loader');
        const aiStudyPlanBtn = document.getElementById('ai-study-plan-btn');
        const aiPlanLoader = document.getElementById('ai-plan-loader');
        const notificationBtn = document.getElementById('notification-settings-btn');

        // Modal elements
        const studyPlanModal = document.getElementById('study-plan-modal');
        const notificationModal = document.getElementById('notification-modal');
        const examSelect = document.getElementById('exam-select');
        const reminderDate = document.getElementById('reminder-date');
        const reminderTime = document.getElementById('reminder-time');
        const addReminderBtn = document.getElementById('add-reminder-btn');
        const remindersList = document.getElementById('reminders-list');

        // Function to render content for a selected career field
        function renderContent(career) {
            const data = examsData[career];
            if (!data) return;

            // Update Exams List
            examsListUl.innerHTML = data.exams.map(exam => `
                <li class="flex flex-col items-start text-gray-800 dark:text-gray-200 border-b border-gray-200 dark:border-gray-700 pb-3 last:border-b-0">
                    <div class="flex items-center mb-1">
                        <i class="fas fa-arrow-alt-circle-right text-purple-500 mr-2"></i>
                        <a href="${exam.link}" target="_blank" class="hover:underline text-lg font-semibold">${exam.name}</a>
                    </div>
                    <p class="text-sm text-gray-600 dark:text-gray-400 ml-5"><span class="font-medium">Eligibility:</span> ${exam.eligibility}</p>
                    <p class="text-sm text-gray-500 dark:text-gray-500 ml-5">${exam.desc}</p>
                </li>
            `).join('');

            // Update Preparation Ideas
            prepIdeasListUl.innerHTML = data.prepIdeas.map(idea => `
                <li>${idea}</li>
            `).join('');

            // Update exam dropdown for notifications
            updateExamDropdown(data.exams);

            // Update Calendar and Upcoming Dates
            renderCalendar(data.dates);
        }

        // Function to update exam dropdown
        function updateExamDropdown(exams) {
            examSelect.innerHTML = '<option value="">Choose an exam...</option>' + 
                exams.map(exam => `<option value="${exam.name}">${exam.name}</option>`).join('');
        }

        // Function to render the calendar
        function renderCalendar(dates) {
            const now = new Date();
            const year = now.getFullYear();
            const month = now.getMonth(); // 0-indexed
            const today = now.getDate();

            const daysInMonth = new Date(year, month + 1, 0).getDate();
            const firstDayOfMonth = new Date(year, month, 1).getDay(); // 0 for Sunday

            calendarViewDiv.innerHTML = `
                <div class="col-span-7 bg-gray-200 dark:bg-gray-700 py-2 rounded-t-lg font-bold text-gray-800 dark:text-white text-center mb-2">
                    ${now.toLocaleString('default', { month: 'long' })} ${year}
                </div>
                ${['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map(day => `<div class="font-bold text-gray-700 dark:text-gray-300">${day}</div>`).join('')}
            `;

            for (let i = 0; i < firstDayOfMonth; i++) {
                calendarViewDiv.innerHTML += '<div></div>';
            }
            
            // Sort dates chronologically
            const sortedDates = [...dates].sort((a, b) => {
                const dateA = new Date(year, a.month - 1, a.day);
                const dateB = new Date(year, b.month - 1, b.day);
                return dateA - dateB;
            });

            examDatesListDiv.innerHTML = `
                <h3 class="font-semibold text-lg mb-2 text-gray-800 dark:text-white">Upcoming Exam Dates</h3>
                <ul class="space-y-1">
                    ${sortedDates.length > 0 ? sortedDates.map(date => {
                        const eventDate = new Date(year, date.month - 1, date.day);
                        return `<li class="text-sm">
                            <span class="font-bold text-purple-600 dark:text-purple-400">${eventDate.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}</span>: ${date.event}
                        </li>`;
                    }).join('') : '<p class="text-gray-500 dark:text-gray-400">No events for this month.</p>'}
                </ul>
            `;
            
            for (let day = 1; day <= daysInMonth; day++) {
                const isExamDay = dates.some(date => date.day === day && date.month === month + 1);
                const isToday = day === today;
                
                let dayClass = '';
                if (isExamDay) dayClass = 'bg-purple-500 text-white rounded-full';
                else if (isToday) dayClass = 'bg-blue-200 dark:bg-blue-700 rounded-full';
                
                calendarViewDiv.innerHTML += `<div class="p-2 aspect-square flex items-center justify-center ${dayClass}">${day}</div>`;
            }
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

        // Function to generate AI study suggestions
        async function getAiSuggestions(careerField) {
            ideasLoader.classList.remove('hidden');
            generateIdeasBtn.disabled = true;
            generateIdeasBtn.textContent = 'Generating...';

            // Simulate AI API call with realistic study tips
            try {
                await new Promise(resolve => setTimeout(resolve, 2000)); // Simulate API delay
                
                const aiSuggestions = getCareerSpecificTips(careerField);
                
                prepIdeasListUl.innerHTML = aiSuggestions.map(idea => `
                    <li>${idea}</li>
                `).join('');
                
            } catch (error) {
                console.error('Error fetching AI suggestions:', error);
                prepIdeasListUl.innerHTML = `<li class="text-red-500">Failed to load new ideas. Please try again later.</li>`;
            } finally {
                ideasLoader.classList.add('hidden');
                generateIdeasBtn.disabled = false;
                generateIdeasBtn.textContent = 'Generate more personalized study tips with AI';
            }
        }

        // Function to get career-specific tips
        function getCareerSpecificTips(career) {
            const tipsByCareer = {
                general: [
                    "Create a daily study schedule with dedicated time slots for each subject (GK, Reasoning, Math, English).",
                    "Use spaced repetition technique for memorizing current affairs and general knowledge facts.",
                    "Practice speed math techniques like Vedic mathematics for faster calculations.",
                    "Join online test series and compete with peers to gauge your preparation level.",
                    "Read newspapers daily and maintain a current affairs diary with monthly compilations."
                ],
                engineering: [
                    "Solve at least 50 numerical problems daily across Physics, Chemistry, and Mathematics.",
                    "Create concept maps linking different topics to understand interconnections.",
                    "Use visualization tools and 3D models to understand complex physics concepts.",
                    "Practice time-bound mock tests weekly to improve speed and accuracy.",
                    "Form study groups to discuss challenging problems and alternative solution methods."
                ],
                medical: [
                    "Use mnemonics and memory palaces for remembering biological classifications and processes.",
                    "Practice drawing and labeling diagrams daily for better retention.",
                    "Create flashcards for quick revision of important facts and figures.",
                    "Study human anatomy using 3D models and interactive applications.",
                    "Correlate theoretical knowledge with practical applications and real-life examples."
                ],
                arts_humanities: [
                    "Develop critical thinking skills by analyzing different perspectives on historical events.",
                    "Practice essay writing on current social and political topics regularly.",
                    "Create timeline charts for better understanding of historical sequences.",
                    "Engage in group discussions and debates to improve articulation skills.",
                    "Read diverse literature to broaden vocabulary and comprehension abilities."
                ],
                commerce_finance: [
                    "Master basic mathematical calculations and percentage problems for quick solving.",
                    "Stay updated with economic news and government policies affecting business.",
                    "Practice case studies and scenario-based questions regularly.",
                    "Understand fundamental accounting principles through practical examples.",
                    "Develop presentation skills for group discussions and personal interviews."
                ],
                pure_science: [
                    "Conduct regular experiments and maintain detailed laboratory notebooks.",
                    "Connect theoretical concepts with real-world applications and current research.",
                    "Practice numerical problems with varying difficulty levels progressively.",
                    "Create hypothesis and test them through logical reasoning and experimentation.",
                    "Stay updated with latest scientific discoveries and Nobel Prize winners."
                ]
            };
            
            return tipsByCareer[career] || tipsByCareer.general;
        }

        // Function to generate AI Study Plan
        async function generateAiStudyPlan() {
            aiPlanLoader.classList.remove('hidden');
            aiStudyPlanBtn.disabled = true;
            aiStudyPlanBtn.innerHTML = '<i class="fas fa-robot mr-2"></i>Generating Plan...';

            try {
                await new Promise(resolve => setTimeout(resolve, 2500)); // Simulate API delay
                
                const studyPlan = generateStudyPlanContent(currentCareer);
                
                document.getElementById('study-plan-content').innerHTML = studyPlan;
                studyPlanModal.style.display = 'block';
                
            } catch (error) {
                console.error('Error generating AI study plan:', error);
                alert('Failed to generate study plan. Please try again later.');
            } finally {
                aiPlanLoader.classList.add('hidden');
                aiStudyPlanBtn.disabled = false;
                aiStudyPlanBtn.innerHTML = '<i class="fas fa-robot mr-2"></i>Generate AI Study Plan';
            }
        }

        // Function to generate study plan content
        function generateStudyPlanContent(career) {
            const plans = {
                general: `
                    <h3 class="text-lg font-semibold mb-3">4-Week Intensive Study Plan - Government Exams</h3>
                    <div class="space-y-4">
                        <div class="border-l-4 border-blue-500 pl-4">
                            <h4 class="font-semibold">Week 1: Foundation Building</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Days 1-2: Complete Quantitative Aptitude basics (Number System, Percentages)</li>
                                <li>• Days 3-4: English fundamentals (Grammar, Vocabulary)</li>
                                <li>• Days 5-6: General Intelligence (Analogy, Classification)</li>
                                <li>• Day 7: Mock test and revision</li>
                            </ul>
                        </div>
                        <div class="border-l-4 border-green-500 pl-4">
                            <h4 class="font-semibold">Week 2: Skill Development</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Days 1-2: Advanced Quantitative Aptitude (Algebra, Geometry)</li>
                                <li>• Days 3-4: Reading Comprehension and Para jumbles</li>
                                <li>• Days 5-6: Logical Reasoning (Coding-Decoding, Direction)</li>
                                <li>• Day 7: Full-length mock test</li>
                            </ul>
                        </div>
                        <div class="border-l-4 border-yellow-500 pl-4">
                            <h4 class="font-semibold">Week 3: Knowledge Enhancement</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Days 1-2: General Knowledge (History, Geography)</li>
                                <li>• Days 3-4: Current Affairs (Last 6 months)</li>
                                <li>• Days 5-6: Science and Technology GK</li>
                                <li>• Day 7: Sectional tests and analysis</li>
                            </ul>
                        </div>
                        <div class="border-l-4 border-purple-500 pl-4">
                            <h4 class="font-semibold">Week 4: Final Preparation</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Days 1-2: Speed improvement and accuracy practice</li>
                                <li>• Days 3-4: Weak area focused revision</li>
                                <li>• Days 5-6: Full mock tests with time management</li>
                                <li>• Day 7: Light revision and relaxation</li>
                            </ul>
                        </div>
                    </div>
                `,
                engineering: `
                    <h3 class="text-lg font-semibold mb-3">4-Week JEE Preparation Plan</h3>
                    <div class="space-y-4">
                        <div class="border-l-4 border-blue-500 pl-4">
                            <h4 class="font-semibold">Week 1: Core Concepts</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Physics: Mechanics (Kinematics, Laws of Motion)</li>
                                <li>• Chemistry: Atomic Structure, Chemical Bonding</li>
                                <li>• Mathematics: Algebra, Trigonometry basics</li>
                                <li>• Daily: 3 hours theory + 2 hours problem solving</li>
                            </ul>
                        </div>
                        <div class="border-l-4 border-green-500 pl-4">
                            <h4 class="font-semibold">Week 2: Advanced Topics</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Physics: Thermodynamics, Wave Motion</li>
                                <li>• Chemistry: Organic Chemistry fundamentals</li>
                                <li>• Mathematics: Calculus, Coordinate Geometry</li>
                                <li>• Practice: Previous year questions topic-wise</li>
                            </ul>
                        </div>
                        <div class="border-l-4 border-yellow-500 pl-4">
                            <h4 class="font-semibold">Week 3: Integration & Practice</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Mixed topic problem solving</li>
                                <li>• Full syllabus mock tests (2 per week)</li>
                                <li>• Error analysis and improvement</li>
                                <li>• Formula revision and shortcuts</li>
                            </ul>
                        </div>
                        <div class="border-l-4 border-purple-500 pl-4">
                            <h4 class="font-semibold">Week 4: Final Polish</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Daily mock tests with time management</li>
                                <li>• Quick revision of important formulas</li>
                                <li>• Stress management and relaxation techniques</li>
                                <li>• Last-minute doubt clearing sessions</li>
                            </ul>
                        </div>
                    </div>
                `,
                medical: `
                    <h3 class="text-lg font-semibold mb-3">4-Week NEET Preparation Plan</h3>
                    <div class="space-y-4">
                        <div class="border-l-4 border-blue-500 pl-4">
                            <h4 class="font-semibold">Week 1: Biology Focus</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Human Physiology (Digestive, Respiratory Systems)</li>
                                <li>• Plant Biology (Photosynthesis, Respiration)</li>
                                <li>• Daily diagram practice (2 hours)</li>
                                <li>• NCERT line-by-line reading</li>
                            </ul>
                        </div>
                        <div class="border-l-4 border-green-500 pl-4">
                            <h4 class="font-semibold">Week 2: Physics & Chemistry</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Physics: Mechanics, Optics</li>
                                <li>• Chemistry: Organic Chemistry, Biomolecules</li>
                                <li>• Numerical problem solving practice</li>
                                <li>• Medical applications focus</li>
                            </ul>
                        </div>
                        <div class="border-l-4 border-yellow-500 pl-4">
                            <h4 class="font-semibold">Week 3: Comprehensive Review</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Full NEET mock tests (3 per week)</li>
                                <li>• Weak topic identification and improvement</li>
                                <li>• Previous year question analysis</li>
                                <li>• Speed building exercises</li>
                            </ul>
                        </div>
                        <div class="border-l-4 border-purple-500 pl-4">
                            <h4 class="font-semibold">Week 4: Exam Readiness</h4>
                            <ul class="text-sm mt-2 space-y-1">
                                <li>• Daily full-length practice tests</li>
                                <li>• Revision of important diagrams and reactions</li>
                                <li>• Time management strategies</li>
                                <li>• Mental preparation and confidence building</li>
                            </ul>
                        </div>
                    </div>
                `
            };

            return plans[career] || plans.general;
        }

        // Notification/Reminder Functions
        function openNotificationModal() {
            notificationModal.style.display = 'block';
            displayReminders();
        }

        function addReminder() {
            const exam = examSelect.value;
            const date = reminderDate.value;
            const time = reminderTime.value;

            if (!exam || !date || !time) {
                alert('Please fill all fields');
                return;
            }

            const reminder = {
                id: Date.now(),
                exam: exam,
                date: date,
                time: time,
                career: currentCareer
            };

            reminders.push(reminder);
            localStorage.setItem('examReminders', JSON.stringify(reminders));
            
            // Reset form
            examSelect.value = '';
            reminderDate.value = '';
            reminderTime.value = '09:00';
            
            displayReminders();
            alert('Reminder set successfully!');
        }

        function displayReminders() {
            if (reminders.length === 0) {
                remindersList.innerHTML = '<p class="text-gray-500">No reminders set yet.</p>';
                return;
            }

            remindersList.innerHTML = reminders.map(reminder => `
                <div class="notification-item">
                    <div>
                        <div class="font-semibold">${reminder.exam}</div>
                        <div class="text-sm text-gray-500">${new Date(reminder.date).toLocaleDateString()} at ${reminder.time}</div>
                    </div>
                    <button onclick="deleteReminder(${reminder.id})" class="text-red-500 hover:text-red-700">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            `).join('');
        }

        function deleteReminder(id) {
            reminders = reminders.filter(r => r.id !== id);
            localStorage.setItem('examReminders', JSON.stringify(reminders));
            displayReminders();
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

        // Modal close functionality
        document.querySelectorAll('.close').forEach(closeBtn => {
            closeBtn.addEventListener('click', (e) => {
                const modalId = e.target.getAttribute('data-modal');
                document.getElementById(modalId).style.display = 'none';
            });
        });

        // Close modal when clicking outside
        window.addEventListener('click', (e) => {
            if (e.target.classList.contains('modal')) {
                e.target.style.display = 'none';
            }
        });

        // Button event listeners
        document.getElementById('theme-toggle').addEventListener('click', toggleTheme);
        generateIdeasBtn.addEventListener('click', () => getAiSuggestions(currentCareer));
        aiStudyPlanBtn.addEventListener('click', generateAiStudyPlan);
        notificationBtn.addEventListener('click', openNotificationModal);
        addReminderBtn.addEventListener('click', addReminder);

        // Check for exam reminders and show notifications
        function checkReminders() {
            const today = new Date();
            const todayString = today.toISOString().split('T')[0];
            
            const todayReminders = reminders.filter(reminder => {
                const reminderDate = new Date(reminder.date);
                return reminderDate.toISOString().split('T')[0] === todayString;
            });

            todayReminders.forEach(reminder => {
                // Show browser notification if supported
                if ('Notification' in window && Notification.permission === 'granted') {
                    new Notification(`Exam Reminder: ${reminder.exam}`, {
                        body: `Scheduled for today at ${reminder.time}`,
                        icon: '/favicon.ico'
                    });
                } else {
                    // Fallback to alert
                    alert(`Exam Reminder: ${reminder.exam} is scheduled for today at ${reminder.time}`);
                }
            });
        }

        // Request notification permission
        function requestNotificationPermission() {
            if ('Notification' in window && Notification.permission === 'default') {
                Notification.requestPermission();
            }
        }

        // Enhanced calendar navigation
        let currentCalendarMonth = new Date().getMonth();
        let currentCalendarYear = new Date().getFullYear();

        function navigateCalendar(direction) {
            if (direction === 'next') {
                currentCalendarMonth++;
                if (currentCalendarMonth > 11) {
                    currentCalendarMonth = 0;
                    currentCalendarYear++;
                }
            } else {
                currentCalendarMonth--;
                if (currentCalendarMonth < 0) {
                    currentCalendarMonth = 11;
                    currentCalendarYear--;
                }
            }
            renderCalendarWithNavigation();
        }

        function renderCalendarWithNavigation() {
            const data = examsData[currentCareer];
            if (!data) return;

            const year = currentCalendarYear;
            const month = currentCalendarMonth;
            const today = new Date();
            const isCurrentMonth = year === today.getFullYear() && month === today.getMonth();
            const todayDate = isCurrentMonth ? today.getDate() : -1;

            const daysInMonth = new Date(year, month + 1, 0).getDate();
            const firstDayOfMonth = new Date(year, month, 1).getDay();

            const monthNames = ['January', 'February', 'March', 'April', 'May', 'June',
                              'July', 'August', 'September', 'October', 'November', 'December'];

            calendarViewDiv.innerHTML = `
                <div class="col-span-7 bg-gray-200 dark:bg-gray-700 py-2 rounded-t-lg font-bold text-gray-800 dark:text-white text-center mb-2 flex justify-between items-center px-4">
                    <button onclick="navigateCalendar('prev')" class="text-purple-600 hover:text-purple-800">
                        <i class="fas fa-chevron-left"></i>
                    </button>
                    <span>${monthNames[month]} ${year}</span>
                    <button onclick="navigateCalendar('next')" class="text-purple-600 hover:text-purple-800">
                        <i class="fas fa-chevron-right"></i>
                    </button>
                </div>
                ${['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map(day => 
                    `<div class="font-bold text-gray-700 dark:text-gray-300 text-center">${day}</div>`
                ).join('')}
            `;

            // Empty cells for days before the first day of month
            for (let i = 0; i < firstDayOfMonth; i++) {
                calendarViewDiv.innerHTML += '<div></div>';
            }

            // Calendar days
            for (let day = 1; day <= daysInMonth; day++) {
                const isExamDay = data.dates.some(date => 
                    date.day === day && date.month === month + 1
                );
                const isToday = day === todayDate;
                
                let dayClass = 'p-2 aspect-square flex items-center justify-center cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-700 rounded';
                
                if (isExamDay) {
                    dayClass += ' bg-purple-500 text-white rounded-full font-bold';
                } else if (isToday) {
                    dayClass += ' bg-blue-200 dark:bg-blue-700 rounded-full font-semibold';
                }

                const examEvent = data.dates.find(date => 
                    date.day === day && date.month === month + 1
                );
                
                const title = examEvent ? examEvent.event : '';
                
                calendarViewDiv.innerHTML += `
                    <div class="${dayClass}" title="${title}">
                        ${day}
                        ${isExamDay ? '<div class="w-2 h-2 bg-yellow-300 rounded-full mt-1"></div>' : ''}
                    </div>
                `;
            }

            // Update exam dates list for current month
            const currentMonthEvents = data.dates.filter(date => date.month === month + 1);
            const sortedEvents = currentMonthEvents.sort((a, b) => a.day - b.day);

            examDatesListDiv.innerHTML = `
                <h3 class="font-semibold text-lg mb-2 text-gray-800 dark:text-white">Exam Events - ${monthNames[month]}</h3>
                <ul class="space-y-1">
                    ${sortedEvents.length > 0 ? 
                        sortedEvents.map(date => {
                            const eventDate = new Date(year, date.month - 1, date.day);
                            return `<li class="text-sm p-2 bg-gray-50 dark:bg-gray-700 rounded">
                                <span class="font-bold text-purple-600 dark:text-purple-400">
                                    ${eventDate.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                                </span>: ${date.event}
                            </li>`;
                        }).join('') : 
                        '<p class="text-gray-500 dark:text-gray-400">No events for this month.</p>'
                    }
                </ul>
            `;
        }

        // Make navigation functions global
        window.navigateCalendar = navigateCalendar;
        window.deleteReminder = deleteReminder;

        // Study progress tracking
        let studyProgress = JSON.parse(localStorage.getItem('studyProgress')) || {};

        function updateStudyProgress(subject, hours) {
            const today = new Date().toISOString().split('T')[0];
            if (!studyProgress[today]) {
                studyProgress[today] = {};
            }
            studyProgress[today][subject] = (studyProgress[today][subject] || 0) + hours;
            localStorage.setItem('studyProgress', JSON.stringify(studyProgress));
        }

        function getWeeklyProgress() {
            const lastWeek = Array.from({length: 7}, (_, i) => {
                const date = new Date();
                date.setDate(date.getDate() - i);
                return date.toISOString().split('T')[0];
            });

            return lastWeek.map(date => ({
                date,
                hours: Object.values(studyProgress[date] || {}).reduce((sum, h) => sum + h, 0)
            }));
        }

        // Enhanced mock test recommendations
        function getMockTestRecommendations(career) {
            const recommendations = {
                general: [
                    { name: "Testbook SSC CHSL Mock Tests", url: "https://testbook.com/ssc-chsl-mock-test", description: "Comprehensive mock tests for SSC CHSL preparation" },
                    { name: "Gradeup Government Exam Tests", url: "https://gradeup.co/", description: "Wide range of government exam mock tests" },
                    { name: "Oliveboard SSC Mock Tests", url: "https://www.oliveboard.in/", description: "High-quality mock tests with detailed analysis" }
                ],
                engineering: [
                    { name: "JEE Main Mock Tests - NTA", url: "https://jeemain.nta.nic.in/", description: "Official mock tests by National Testing Agency" },
                    { name: "Embibe JEE Practice", url: "https://www.embibe.com/", description: "AI-powered personalized practice tests" },
                    { name: "Unacademy JEE Test Series", url: "https://unacademy.com/", description: "Comprehensive test series by top educators" }
                ],
                medical: [
                    { name: "NEET Mock Tests - NTA", url: "https://neet.nta.nic.in/", description: "Official NEET practice tests" },
                    { name: "Aakash Digital NEET Tests", url: "https://www.aakash.ac.in/", description: "Expert-designed mock tests with analysis" },
                    { name: "ALLEN Online Test Series", url: "https://www.allen.ac.in/", description: "Comprehensive NEET preparation tests" }
                ]
            };

            return recommendations[career] || recommendations.general;
        }

        // Study tips based on performance
        function getPersonalizedTips(weakAreas) {
            const tipDatabase = {
                'mathematics': [
                    "Practice mental math for 15 minutes daily to improve calculation speed",
                    "Create a formula sheet and review it every morning",
                    "Solve previous year questions topic-wise before attempting mixed practice"
                ],
                'reasoning': [
                    "Practice pattern recognition exercises daily",
                    "Time yourself while solving reasoning questions to build speed",
                    "Learn shortcut methods for common question types"
                ],
                'english': [
                    "Read editorial articles daily to improve comprehension",
                    "Learn 10 new words daily and use them in sentences",
                    "Practice grammar rules with example sentences"
                ],
                'science': [
                    "Create concept maps to connect related topics",
                    "Practice numerical problems daily",
                    "Use mnemonics for memorizing formulas and facts"
                ]
            };

            return weakAreas.flatMap(area => 
                tipDatabase[area.toLowerCase()] || ["Focus more practice time on this subject"]
            );
        }

        // Performance analytics
        function generatePerformanceReport() {
            const mockTestResults = JSON.parse(localStorage.getItem('mockTestResults')) || [];
            
            if (mockTestResults.length === 0) {
                return "No mock test data available. Take some mock tests to see your performance analytics.";
            }

            const averageScore = mockTestResults.reduce((sum, result) => sum + result.score, 0) / mockTestResults.length;
            const trend = mockTestResults.length > 1 ? 
                (mockTestResults[mockTestResults.length - 1].score > mockTestResults[0].score ? "improving" : "declining") : "steady";

            return `
                <div class="performance-report">
                    <h4 class="font-semibold mb-2">Performance Analytics</h4>
                    <p>Average Score: <span class="font-bold text-blue-600">${averageScore.toFixed(1)}%</span></p>
                    <p>Trend: <span class="font-bold ${trend === 'improving' ? 'text-green-600' : 'text-red-600'}">${trend}</span></p>
                    <p>Tests Taken: <span class="font-bold">${mockTestResults.length}</span></p>
                </div>
            `;
        }

        // Initialize application
        function initializeApp() {
            // Apply saved theme
            if (localStorage.getItem('theme') === 'dark') {
                document.documentElement.classList.add('dark');
                document.getElementById('theme-toggle').classList.add('active');
                document.getElementById('theme-icon').classList.remove('fa-sun');
                document.getElementById('theme-icon').classList.add('fa-moon');
            }

            // Request notification permission
            requestNotificationPermission();

            // Load initial content
            renderContent(currentCareer);

            // Check for daily reminders
            checkReminders();

            // Set up daily reminder check
            setInterval(checkReminders, 60000 * 60); // Check every hour
        }

        // Initialize when page loads
        window.addEventListener('load', initializeApp);

        // Export functions for testing (optional)
        window.EduAdvisor = {
            renderContent,
            toggleTheme,
            getAiSuggestions,
            generateAiStudyPlan,
            addReminder,
            checkReminders,
            updateStudyProgress,
            getWeeklyProgress,
            getMockTestRecommendations,
            generatePerformanceReport
        };

        // Add keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Alt + T for theme toggle
            if (e.altKey && e.key === 't') {
                e.preventDefault();
                toggleTheme();
            }
            
            // Alt + M for mock tests
            if (e.altKey && e.key === 'm') {
                e.preventDefault();
                window.open('https://testbook.com/online-test-series/', '_blank');
            }
            
            // Alt + N for notifications
            if (e.altKey && e.key === 'n') {
                e.preventDefault();
                openNotificationModal();
            }
            
            // Escape to close modals
            if (e.key === 'Escape') {
                document.querySelectorAll('.modal').forEach(modal => {
                    modal.style.display = 'none';
                });
            }
        });

        // Add service worker for offline functionality (if needed)
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/sw.js').catch(console.error);
        }

        console.log('EduAdvisor application initialized successfully!');
        console.log('Available keyboard shortcuts:');
        console.log('Alt + T: Toggle theme');
        console.log('Alt + M: Open mock tests');
        console.log('Alt + N: Open notifications');
        console.log('Escape: Close modals');

    </script>
</body>
</html>

"""
PROGRESS_TRACKING_HTML="""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduAdvisor | Progress Dashboard</title>
    <!-- Tailwind CSS for modern styling -->
    <script src="https://cdn.tailwindcss.com"></script>
    <!-- Chart.js for beautiful, interactive charts -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <!-- Font Awesome for icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        /* Import a clean, modern font */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        body {
            font-family: 'Inter', sans-serif;
            background-color: #f3f4f6; /* Light gray background */
        }
        .card {
            background-color: #ffffff;
            border-radius: 16px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.1);
        }
        .btn-primary {
            background: linear-gradient(135deg, #8b5cf6, #a855f7);
            color: white;
            padding: 12px 24px;
            border-radius: 9999px; /* Pill shape */
            font-weight: 600;
            transition: all 0.3s ease;
        }
        .btn-primary:hover {
            transform: scale(1.05);
            box-shadow: 0 4px 15px rgba(139, 92, 246, 0.4);
        }
    </style>
</head>
<body class="p-8">

    <div class="flex flex-col items-center">
        <!-- Dashboard Header -->
        <header class="text-center mb-8">
            <h1 class="text-4xl font-extrabold text-purple-600 mb-2">Progress Dashboard</h1>
            <p class="text-gray-500 font-medium">Track your academic and skill development over time.</p>
        </header>

        <main class="w-full max-w-4xl space-y-8">
            <!-- Latest Scores Card -->
            <div class="card p-6 text-center">
                <h2 class="text-2xl font-bold text-gray-800 mb-4">Your Latest Scores</h2>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                        <h3 class="text-xl font-semibold text-gray-600">Academic Score</h3>
                        <p id="academic-score" class="text-5xl font-extrabold text-purple-500 mt-2">--</p>
                    </div>
                    <div>
                        <h3 class="text-xl font-semibold text-gray-600">Skill Score</h3>
                        <p id="skill-score" class="text-5xl font-extrabold text-green-500 mt-2">--</p>
                    </div>
                </div>
                <!-- Button to add new data -->
                <button id="add-score-btn" class="btn-primary mt-6">Add New Mock Score</button>
            </div>

            <!-- Progress Chart Card -->
            <div class="card p-6">
                <h2 class="text-xl font-bold text-gray-800 mb-4">Progress Over Time</h2>
                <!-- Canvas element for the chart -->
                <canvas id="progressChart"></canvas>
            </div>
        </main>
    </div>

    <script>
        // DOM element references
        const academicScoreEl = document.getElementById('academic-score');
        const skillScoreEl = document.getElementById('skill-score');
        const chartCtx = document.getElementById('progressChart').getContext('2d');
        const addScoreBtn = document.getElementById('add-score-btn');
        let progressChartInstance = null;
        let progressData = []; // Array to hold our data points

        const STORAGE_KEY = 'eduAdvisorProgressData';

        // Function to save data to local storage
        const saveData = (data) => {
            try {
                localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
            } catch (e) {
                console.error("Failed to save to local storage", e);
            }
        };

        // Function to load data from local storage
        const loadData = () => {
            try {
                const storedData = localStorage.getItem(STORAGE_KEY);
                return storedData ? JSON.parse(storedData) : [];
            } catch (e) {
                console.error("Failed to load from local storage", e);
                return [];
            }
        };
        
        // Function to render the chart
        const renderChart = () => {
            // Destroy any existing chart instance to prevent duplicates
            if (progressChartInstance) {
                progressChartInstance.destroy();
            }
            
            // Map the data to chart-friendly arrays
            const labels = progressData.map((d, index) => `Entry ${index + 1}`);
            const academicScores = progressData.map(d => d.academicScore);
            const skillScores = progressData.map(d => d.skillScore);

            progressChartInstance = new Chart(chartCtx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'Academic Score',
                            data: academicScores,
                            borderColor: '#8b5cf6',
                            backgroundColor: 'rgba(139, 92, 246, 0.2)',
                            tension: 0.4,
                            fill: true,
                            pointRadius: 5,
                            pointHoverRadius: 7,
                            pointBackgroundColor: '#8b5cf6',
                        },
                        {
                            label: 'Skill Score',
                            data: skillScores,
                            borderColor: '#22c55e',
                            backgroundColor: 'rgba(34, 197, 94, 0.2)',
                            tension: 0.4,
                            fill: true,
                            pointRadius: 5,
                            pointHoverRadius: 7,
                            pointBackgroundColor: '#22c55e',
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: { 
                            beginAtZero: true, 
                            max: 100,
                            grid: {
                                color: '#e5e7eb'
                            }
                        },
                        x: {
                            grid: {
                                color: '#e5e7eb'
                            }
                        }
                    },
                    plugins: {
                        legend: {
                            position: 'top',
                            labels: {
                                usePointStyle: true,
                                padding: 20
                            }
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                            backgroundColor: 'rgba(0, 0, 0, 0.7)',
                            bodyFont: {
                                size: 14,
                                family: 'Inter'
                            },
                            titleFont: {
                                size: 16,
                                family: 'Inter',
                                weight: 'bold'
                            }
                        }
                    }
                }
            });
        };

        // Function to update the UI with the latest scores
        const updateUI = () => {
            if (progressData.length > 0) {
                const latest = progressData[progressData.length - 1];
                academicScoreEl.textContent = latest.academicScore.toFixed(0) + '%';
                skillScoreEl.textContent = latest.skillScore.toFixed(0) + '%';
            } else {
                academicScoreEl.textContent = '--';
                skillScoreEl.textContent = '--';
            }
            renderChart();
        };

        // Event handler for the "Add New Score" button
        const addMockScore = () => {
            const academicScore = Math.floor(Math.random() * 50) + 50;
            const skillScore = Math.floor(Math.random() * 50) + 50;
            
            const newScore = {
                academicScore: academicScore,
                skillScore: skillScore,
                timestamp: new Date().toISOString()
            };
            
            progressData.push(newScore);
            saveData(progressData); // Save the updated data
            updateUI(); // Refresh the UI
        };

        // Add event listener to the button
        addScoreBtn.addEventListener('click', addMockScore);
        
        // Initial setup on page load
        document.addEventListener('DOMContentLoaded', () => {
            progressData = loadData(); // Load any existing data
            updateUI(); // Render the UI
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
    return render_template('splash_screen.html')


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
            session['user_id'] = user['id']
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password. Please try again.', 'error')
            # Stay on the login page, so render the template
            return render_template('login.html')

    return render_template('login.html')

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
    user_id = session.get('user_id')
    user_name = session.get('username', 'User')
    user_email = session.get('email', '')
    
    # Get user data from users table
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user_data = cursor.fetchone()
    conn.close()
    
    # Get user profile from user_profiles table
    user_profile = get_user_profile(user_id)
    
    return render_template('dashboard_screen.html', 
                         user_name=user_name, 
                         user_id=user_id, 
                         user_email=user_email,
                         user_data=user_data,
                         user_profile=user_profile)

@app.route('/theme-test')
def theme_test():
    """Theme test page to demonstrate global theme functionality."""
    return render_template('theme_test.html')

@app.route('/sidebar-test')
def sidebar_test():
    """Sidebar test page to verify sidebar visibility and alignment."""
    return render_template('sidebar_test.html')

@app.route('/academic_profile')
@login_required
def academic_profile():
    return render_template('academic_profile.html')

@app.route('/api/analyze-marksheet', methods=['POST'])
def analyze_marksheet():
    """
    Receives extracted text from the frontend, uses a generative AI model
    to analyze the data and provide career recommendations in JSON format.
    """
    try:
        # Load the Google API key from environment variables
        api_key = os.environ.get('GOOGLE_API_KEY')
        if not api_key:
            return jsonify({"error": "API key is not set. Please set the GOOGLE_API_KEY environment variable."}), 500

        # Get the extracted text from the request body
        data = request.json
        extracted_text = data.get('extractedText', '')
        
        if not extracted_text:
            return jsonify({"error": "No text provided"}), 400

        # Create a detailed prompt for the AI
        prompt = f"""
        You are an expert career counselor. Analyze the following academic data from a student's marksheet to provide career guidance.
        
        The data is:
        {extracted_text}
        
        Based on the academic performance and subjects, provide a detailed analysis. Your analysis should include:
        1.  A list of "strengths" identified from the data.
        2.  A list of at least 3-5 "recommendations," where each recommendation is an object with:
            a.  "careerField" (e.g., "Computer Science", "Medical", "Business")
            b.  "confidenceLevel" (a string like "High", "Medium", "Low")
            c.  "specificOptions" (an array of related career options, like "Software Engineer", "Data Scientist")
        3.  A list of "nextSteps" the student should take (e.g., "Take a career aptitude test," "Research universities," "Improve math skills").

        Ensure your response is a single, valid JSON object with the following structure:
        {{
            "analysis": {{
                "strengths": ["...", "..."],
                "recommendations": [
                    {{
                        "careerField": "...",
                        "confidenceLevel": "...",
                        "specificOptions": ["...", "..."]
                    }}
                ],
                "nextSteps": ["...", "..."]
            }}
        }}
        """

        analysis_json = None

        # Try multiple model names via SDK first
        try:
            genai.configure(api_key=api_key)
            model_names = [
                'gemini-1.5-flash',
                'gemini-1.5-flash-001',
                'gemini-1.5-pro-001',
                'gemini-1.0-pro'
            ]
            last_err = None
            for model_name in model_names:
                try:
                    model = genai.GenerativeModel(
                        model_name=model_name,
                        generation_config={"response_mime_type": "application/json"}
                    )
                    response = model.generate_content(prompt)
                    analysis_json = json.loads(response.text)
                    break
                except Exception as e_sdk:
                    last_err = e_sdk
            if analysis_json is None and last_err:
                raise last_err
        except Exception as sdk_err:
            # Try REST fallback with a preview model
            try:
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}]
                }
                rest_model = 'gemini-2.5-flash-preview-05-20'
                api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{rest_model}:generateContent?key={api_key}"
                r = requests.post(api_url, json=payload, timeout=30)
                r.raise_for_status()
                result = r.json()
                text_response = result['candidates'][0]['content']['parts'][0]['text']
                analysis_json = json.loads(text_response)
            except Exception as rest_err:
                # Final local heuristic fallback to avoid 500s
                try:
                    strengths = []
                    recommendations = []
                    next_steps = [
                        "Research colleges offering your best-scored subjects",
                        "Prepare a study plan for weak areas",
                        "Talk to a mentor about career options"
                    ]
                    t_lower = extracted_text.lower()
                    if any(k in t_lower for k in ['math', 'mathematics', 'physics']):
                        strengths.append('Strong quantitative aptitude')
                        recommendations.append({
                            "careerField": "Engineering / Data",
                            "confidenceLevel": "Medium",
                            "specificOptions": ["Software Engineer", "Data Analyst", "Mechanical Engineer"]
                        })
                    if any(k in t_lower for k in ['biology', 'zoology', 'botany', 'chemistry']):
                        strengths.append('Good life-science foundation')
                        recommendations.append({
                            "careerField": "Healthcare / Biotech",
                            "confidenceLevel": "Medium",
                            "specificOptions": ["Doctor (via NEET)", "Biotech Research", "Pharmacy"]
                        })
                    if any(k in t_lower for k in ['english', 'language', 'history', 'economics', 'commerce']):
                        strengths.append('Communication and theory-driven subjects')
                        recommendations.append({
                            "careerField": "Business / Arts",
                            "confidenceLevel": "Medium",
                            "specificOptions": ["Business Administration", "Economics", "Mass Communication"]
                        })
                    if not strengths:
                        strengths = ["Consistent academic performance"]
                        recommendations = [{
                            "careerField": "General UG Pathways",
                            "confidenceLevel": "Low",
                            "specificOptions": ["B.Sc.", "B.Com", "BA"]
                        }]
                    analysis_json = {"analysis": {
                        "strengths": strengths,
                        "recommendations": recommendations,
                        "nextSteps": next_steps
                    }}
                except Exception:
                    return jsonify({"error": f"An error occurred on the server: {str(sdk_err)}"}), 500
        
        # Persist the extracted text and analysis for the logged-in user (if any)
        try:
            user_id = session.get('user_id')
            if user_id:
                conn = get_db_connection()
                cur = conn.cursor()
                try:
                    cur.execute(
                        'INSERT INTO academic_profiles (user_id, extracted_text, analysis_json) VALUES (?, ?, ?)',
                        (user_id, extracted_text, json.dumps(analysis_json))
                    )
                except Exception as first_insert_err:
                    # Attempt on-the-fly migration for missing columns, then retry once
                    try:
                        cols = [row[1] for row in cur.execute("PRAGMA table_info(academic_profiles)").fetchall()]
                        if 'extracted_text' not in cols:
                            cur.execute("ALTER TABLE academic_profiles ADD COLUMN extracted_text TEXT")
                        if 'analysis_json' not in cols:
                            cur.execute("ALTER TABLE academic_profiles ADD COLUMN analysis_json TEXT")
                        if 'created_at' not in cols:
                            cur.execute("ALTER TABLE academic_profiles ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
                        # Retry insert
                        cur.execute(
                            'INSERT INTO academic_profiles (user_id, extracted_text, analysis_json) VALUES (?, ?, ?)',
                            (user_id, extracted_text, json.dumps(analysis_json))
                        )
                    except Exception as second_err:
                        print(f"Second-chance migration/insert failed: {second_err}")
                        raise first_insert_err
                conn.commit()
                conn.close()
        except Exception as db_err:
            # Non-fatal: log server-side, still return analysis
            print(f"Failed to persist academic profile: {db_err}")

        # Return the AI's analysis as a JSON response to the frontend
        return jsonify(analysis_json)

    except Exception as e:
        # Log the error for debugging purposes
        print(f"An error occurred: {e}")
        return jsonify({"error": f"An error occurred on the server: {str(e)}"}), 500


# Fetch saved analyses for the logged-in user
@app.route('/api/academic_profiles', methods=['GET'])
@login_required
def list_academic_profiles():
    try:
        user_id = session.get('user_id')
        conn = get_db_connection()
        cur = conn.cursor()
        rows = cur.execute(
            'SELECT id, extracted_text, analysis_json, created_at FROM academic_profiles WHERE user_id = ? ORDER BY created_at DESC',
            (user_id,)
        ).fetchall()
        conn.close()
        results = []
        for row in rows:
            results.append({
                'id': row['id'],
                'extracted_text': row['extracted_text'],
                'analysis': json.loads(row['analysis_json']) if row['analysis_json'] else None,
                'created_at': row['created_at']
            })
        return jsonify({'success': True, 'items': results})
    except Exception as e:
        print(f"Error loading academic profiles: {e}")
        return jsonify({'success': False, 'message': 'Error loading analyses'}), 500


@app.route('/career_exploration')
@login_required
def career_exploration():
    """Serves the main career exploration HTML page."""
    return render_template('career_exploration.html')


@app.route('/api/predict_growth', methods=['POST'])
def predict_growth():
    """
    Handles the dynamic career growth prediction using the Gemini API.
    This endpoint now requests the full set of data points (Confidence,
    Growth, Past, Present, Future, Drivers, Challenges) and returns
    the raw text response for the frontend to parse.
    """
    data = request.json
    career_title = data.get('career_title')

    if not career_title:
        return jsonify({"error": "Missing career title"}), 400

    # The prompt for the Gemini model to get a raw text response
    prompt = f"""Provide a detailed career analysis for the {career_title} field. The analysis should be formatted exactly as follows:
Confidence: {{number 0-100}}
Growth: {{past score from 0-100}}, {{present score from 0-100}}, {{future score from 0-100}}
Drivers: {{list of 3-4 key drivers, separated by semicolons}}
Challenges: {{list of 3-4 significant challenges, separated by semicolons}}
Past: {{brief, concise summary of its past}}
Present: {{brief, concise summary of its present}}
Future: {{brief, concise summary of its future outlook}}"""

    try:
        # Construct the payload for the Gemini API call
        payload = {
            "contents": [
                {
                    "parts": [
                        { "text": prompt }
                    ]
                }
            ]
        }
        
        # API key is left as an empty string, as per instructions.
        api_key = "AIzaSyAdc5DFA3ZYDhBjsgZ9dED7VnKaVBB5ON8"
        api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key={api_key}"

        response = requests.post(api_url, json=payload)
        response.raise_for_status()  # Raise an exception for bad status codes

        result = response.json()
        
        if result and 'candidates' in result and len(result['candidates']) > 0:
            text_response = result['candidates'][0]['content']['parts'][0]['text']
            # Return the raw text string to the frontend
            return text_response, 200
        else:
            return jsonify({"error": "No valid response from API"}), 500

    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"API request failed: {str(e)}"}), 500

@app.route('/skill_assessment')
@login_required
def skill_assessment():
    return render_template('skill_assessment.html')


@app.route('/api/get_progress', methods=['GET'])
@login_required
def get_progress():
    """API endpoint to get the progress data for the current user."""
    user_id = session.get('user_id')
    conn = get_db_connection()
    progress_data = conn.execute('SELECT academic_score, skill_score, timestamp FROM progress WHERE user_id = ? ORDER BY timestamp', (user_id,)).fetchall()
    conn.close()
    
    # Convert rows to a list of dictionaries for JSON serialization
    progress_list = [dict(row) for row in progress_data]
    return jsonify({'progress': progress_list})

@app.route('/api/update_progress', methods=['POST'])
@login_required
def update_progress():
    """API endpoint to update a user's progress."""
    user_id = session.get('user_id')
    data = request.get_json()
    academic_score = data.get('academic_score')
    skill_score = data.get('skill_score')

    if academic_score is None or skill_score is None:
        return jsonify({'error': 'Missing scores'}), 400

    conn = get_db_connection()
    conn.execute('INSERT INTO progress (user_id, academic_score, skill_score) VALUES (?, ?, ?)', (user_id, academic_score, skill_score))
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Progress updated successfully!'}), 200

@app.route('/exams')
@login_required
def exams():
    return render_template('exams.html')

@app.route('/feedback')
@login_required
def feedback():
    return render_template('feedback.html')

@app.route('/progress-analytics')
@login_required
def progress_analytics():
    return render_template('enhanced_progress_tracking.html')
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
@app.route('/sw.js')
def sw():
    return send_from_directory('.', 'sw.js')

@app.route('/favicon.ico')
def favicon():
    # Serve a placeholder favicon to avoid 404s
    return ('', 204)

@app.route('/logout')
def logout():
    """Clear the session and log the user out"""
    session.clear()
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('login'))

@app.route('/api/save_profile', methods=['POST'])
@login_required
def save_profile_api():
    """API endpoint to save user profile to database."""
    user_id = session.get('user_id')
    profile_data = request.get_json()
    
    if save_user_profile(user_id, profile_data):
        return jsonify({'success': True, 'message': 'Profile saved successfully'})
    else:
        return jsonify({'success': False, 'message': 'Failed to save profile'})

@app.route('/api/get_profile')
@login_required
def get_profile_api():
    """API endpoint to get user profile from database."""
    user_id = session.get('user_id')
    profile = get_user_profile(user_id)
    
    if profile:
        return jsonify({
            'success': True,
            'profile': {
                'name': profile['full_name'],
                'email': profile['email'],
                'phone': profile['phone'],
                'image': profile['profile_image'],
                'assessments': profile['assessments'],
                'skillScore': profile['skill_score'],
                'progress': profile['progress'],
                'joinDate': profile['join_date']
            }
        })
    else:
        return jsonify({'success': False, 'message': 'No profile found'})

# API endpoint for checking login status
@app.route('/api/check_login')
def check_login():
    """API endpoint to check if user is logged in"""
    return jsonify({
        'logged_in': session.get('logged_in', False),
        'username': session.get('username', '')
    })

@app.route('/api/get-progress-data')
@login_required
def get_progress_data():
    """API endpoint to get progress data for the progress tracking page"""
    # This endpoint is for compatibility, but the progress tracking now uses local data
    return jsonify({
        'screen_stats': [],
        'daily_totals': [],
        'total_sessions': 0,
        'total_time_spent': 0
    })

@app.route('/api/get-engagement-insights')
@login_required
def get_engagement_insights():
    """API endpoint to get engagement insights for the progress tracking page"""
    # This endpoint is for compatibility, but the progress tracking now uses local data
    return jsonify({
        'total_time_spent': 0,
        'total_sessions': 0,
        'engagement_level': 'low',
        'most_engaged_screen': None,
        'average_session_duration': 0
    })

# Debug endpoint to check session status
@app.route('/api/debug/session', methods=['GET'])
def debug_session():
    """Debug endpoint to check session status"""
    return jsonify({
        'user_id': session.get('user_id'),
        'email': session.get('email'),
        'username': session.get('username'),
        'logged_in': session.get('logged_in', False),
        'session_keys': list(session.keys())
    })

# Test endpoint for chat
@app.route('/api/test/chat', methods=['POST'])
def test_chat():
    """Test endpoint for chat functionality"""
    return jsonify({
        'success': True,
        'message': 'Chat test successful',
        'ai_response': 'Hello! This is a test response from the chat system.'
    })

# Chat API Endpoints
@app.route('/api/chat/send_message', methods=['POST'])
def send_chat_message():
    """API endpoint to send a chat message"""
    try:
        data = request.get_json()
        message = data.get('message', '').strip()
        session_id = data.get('session_id', '')
        
        print(f"Sending message: {message}, session_id: {session_id}")
        
        if not message:
            return jsonify({'success': False, 'message': 'Message cannot be empty'}), 400
        
        user_id = session.get('user_id', 0)  # Use 0 for anonymous users
        print(f"User ID: {user_id}")
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Create or update chat session
        cursor.execute('''
            INSERT OR REPLACE INTO chat_sessions (user_id, session_id, last_activity, is_active)
            VALUES (?, ?, CURRENT_TIMESTAMP, 1)
        ''', (user_id, session_id))
        
        # Save user message
        cursor.execute('''
            INSERT INTO chat_messages (user_id, session_id, message, is_user)
            VALUES (?, ?, ?, 1)
        ''', (user_id, session_id, message))
        
        # Generate AI response
        ai_response = generate_ai_chat_response(message)
        print(f"Generated AI response: {ai_response}")
        
        # Save AI response
        cursor.execute('''
            INSERT INTO chat_messages (user_id, session_id, message, is_user)
            VALUES (?, ?, ?, 0)
        ''', (user_id, session_id, ai_response))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True, 
            'message': 'Message sent successfully',
            'ai_response': ai_response
        })
        
    except Exception as e:
        print(f"Error sending message: {str(e)}")
        return jsonify({'success': False, 'message': f'Error sending message: {str(e)}'}), 500

@app.route('/api/chat/get_messages/<session_id>', methods=['GET'])
def get_chat_messages(session_id):
    """API endpoint to get chat messages for a session"""
    try:
        user_id = session.get('user_id', 0)  # Use 0 for anonymous users
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get messages for this session
        cursor.execute('''
            SELECT message, is_user, created_at
            FROM chat_messages 
            WHERE user_id = ? AND session_id = ?
            ORDER BY created_at ASC
        ''', (user_id, session_id))
        
        messages = []
        for row in cursor.fetchall():
            messages.append({
                'message': row[0],
                'is_user': bool(row[1]),
                'created_at': row[2]
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'messages': messages
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': 'Error retrieving messages'}), 500

@app.route('/api/chat/create_session', methods=['POST'])
def create_chat_session():
    """API endpoint to create a new chat session"""
    try:
        user_id = session.get('user_id', 0)  # Use 0 for anonymous users
        print(f"Creating chat session for user_id: {user_id}")
        
        session_id = 'chat_' + str(int(time.time() * 1000))
        print(f"Generated session_id: {session_id}")
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Create new chat session (allow anonymous users with user_id = 0)
        cursor.execute('''
            INSERT INTO chat_sessions (user_id, session_id, is_active)
            VALUES (?, ?, 1)
        ''', (user_id, session_id))
        
        conn.commit()
        conn.close()
        
        print(f"Chat session created successfully: {session_id}")
        return jsonify({
            'success': True,
            'session_id': session_id
        })
        
    except Exception as e:
        print(f"Error creating chat session: {str(e)}")
        return jsonify({'success': False, 'message': f'Error creating session: {str(e)}'}), 500

def generate_ai_chat_response(user_message):
    """Generate AI response for chat messages"""
    message = user_message.lower()
    
    # Enhanced knowledge base for more dynamic responses
    responses = {
        'greeting': [
            "Hello! I'm your EduAdvisor support assistant. How can I help you today?",
            "Hi there! I'm here to assist you with any questions about EduAdvisor. What would you like to know?",
            "Welcome! I'm your AI assistant. Feel free to ask me anything about the platform."
        ],
        'profile': [
            "To access your academic profile, click on 'Academic Profile' in the sidebar. You can view and edit your personal information, academic details, and upload your marksheets there.",
            "Your academic profile is where you manage all your personal and academic information. Navigate to it from the left sidebar menu."
        ],
        'upload': [
            "You can upload your marksheets in the Academic Profile section. The system supports PDF and image formats for both 10th and 12th grade marksheets.",
            "To upload marksheets, go to Academic Profile and scroll down to the upload section. Make sure your files are in PDF or image format."
        ],
        'career': [
            "Career recommendations are generated based on your academic profile and uploaded marksheets. Make sure you have completed your profile and uploaded your marksheets for accurate recommendations.",
            "Our AI analyzes your academic performance and interests to provide personalized career suggestions. Complete your profile first for the best results."
        ],
        'exams': [
            "Exam preparation resources are available in the 'Entrance Exams' section. You can find exam-specific information, preparation tips, and relevant study materials there.",
            "Check out the Entrance Exams section for comprehensive exam preparation resources and study guides tailored to different entrance exams."
        ],
        'progress': [
            "Progress tracking helps you monitor your learning journey. Use different sections of the platform regularly for accurate tracking and insights.",
            "Your progress is tracked across all platform activities. Check the Progress Analytics section for detailed insights into your learning journey."
        ],
        'help': [
            "I can help you with:\n• Accessing your profile\n• Uploading marksheets\n• Career recommendations\n• Exam preparation\n• Progress tracking\n• Navigation issues\n\nWhat specific help do you need?",
            "Here's what I can assist you with:\n• Profile management\n• Academic data upload\n• Career guidance\n• Exam resources\n• Learning progress\n• Technical support\n\nJust ask me anything!"
        ],
        'default': [
            "I understand you need help with EduAdvisor. Could you please be more specific about what you're looking for?",
            "I'm here to help! Please let me know what specific aspect of EduAdvisor you'd like assistance with.",
            "Feel free to ask me about any feature or functionality you'd like to explore on the platform."
        ]
    }
    
    # Determine response category
    if any(word in message for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening']):
        return random.choice(responses['greeting'])
    elif any(word in message for word in ['profile', 'academic', 'personal', 'information']):
        return random.choice(responses['profile'])
    elif any(word in message for word in ['upload', 'marksheet', 'document', 'file']):
        return random.choice(responses['upload'])
    elif any(word in message for word in ['career', 'recommendation', 'job', 'profession']):
        return random.choice(responses['career'])
    elif any(word in message for word in ['exam', 'preparation', 'study', 'entrance']):
        return random.choice(responses['exams'])
    elif any(word in message for word in ['progress', 'tracking', 'analytics', 'performance']):
        return random.choice(responses['progress'])
    elif any(word in message for word in ['help', 'support', 'assistance', 'guide']):
        return random.choice(responses['help'])
    else:
        return random.choice(responses['default'])

if __name__ == '__main__':
    # Initialize database before running the app
    init_db()
    app.run(debug=True)
