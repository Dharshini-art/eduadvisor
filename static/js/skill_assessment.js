// Assessment Data and State Management
class SkillAssessment {
    constructor() {
        this.currentQuestion = 0;
        this.answers = [];
        this.score = 0;
        this.skills = {
            mathematics: 0,
            science: 0,
            language: 0,
            criticalThinking: 0,
            creativity: 0
        };
        this.badges = [];
        this.totalPoints = 0;
        this.startTime = null;
        this.endTime = null;
        this.streak = 0;
        this.correctAnswers = 0;
        this.level = 1;
        this.timerInterval = null;
        this.motivationalMessages = [
            "🔥 You're on fire! Keep it up!",
            "💪 Amazing progress! You've got this!",
            "🌟 Stellar performance! You're a star!",
            "🚀 Blasting through these questions!",
            "🎯 Right on target! Fantastic work!",
            "⚡ Lightning fast thinking!",
            "🧠 Your brain is in beast mode!",
            "🎊 Celebration time! You're crushing it!",
            "💎 You're a diamond in the rough!",
            "🏆 Champion mindset activated!"
        ];
        this.personalityTraits = {
            analytical: 0,
            creative: 0,
            practical: 0,
            intuitive: 0
        };
        
        this.questions = [
            // Mathematics Questions (5 questions)
            {
                category: "mathematics",
                title: "Algebraic Problem Solving",
                text: "If 3x + 7 = 22, what is the value of x?",
                options: ["x = 3", "x = 5", "x = 7", "x = 9"],
                correct: 1,
                points: 10,
                difficulty: "medium"
            },
            {
                category: "mathematics", 
                title: "Geometry Application",
                text: "What is the area of a triangle with base 8 units and height 6 units?",
                options: ["24 square units", "28 square units", "32 square units", "48 square units"],
                correct: 0,
                points: 10,
                difficulty: "easy"
            },
            {
                category: "mathematics",
                title: "Statistics Interpretation",
                text: "In a class of 30 students, the average test score is 85. If 5 students scored 95, what's the average of the remaining 25 students?",
                options: ["80", "82", "83", "85"],
                correct: 1,
                points: 15,
                difficulty: "hard"
            },
            {
                category: "mathematics",
                title: "Probability Calculation", 
                text: "What's the probability of rolling two dice and getting a sum of 7?",
                options: ["1/6", "1/9", "1/12", "1/36"],
                correct: 0,
                points: 12,
                difficulty: "medium"
            },
            {
                category: "mathematics",
                title: "Function Analysis",
                text: "If f(x) = 2x² - 3x + 1, what is f(3)?",
                options: ["10", "12", "16", "18"],
                correct: 0,
                points: 12,
                difficulty: "medium"
            },

            // Science Questions (5 questions)
            {
                category: "science",
                title: "Chemical Reactions",
                text: "What happens when you mix an acid with a base?",
                options: ["Explosion occurs", "Temperature decreases", "Neutralization occurs", "Gas is always produced"],
                correct: 2,
                points: 10,
                difficulty: "easy"
            },
            {
                category: "science",
                title: "Physics Motion",
                text: "An object accelerates at 2 m/s² for 5 seconds. If it started from rest, what's its final velocity?",
                options: ["5 m/s", "7 m/s", "10 m/s", "25 m/s"],
                correct: 2,
                points: 12,
                difficulty: "medium"
            },
            {
                category: "science",
                title: "Biology Genetics",
                text: "If both parents have brown eyes (Bb), what's the probability their child will have blue eyes (bb)?",
                options: ["0%", "25%", "50%", "75%"],
                correct: 1,
                points: 15,
                difficulty: "hard"
            },
            {
                category: "science",
                title: "Environmental Science",
                text: "Which of the following is the most effective way to reduce carbon footprint?",
                options: ["Using LED bulbs", "Recycling paper", "Using renewable energy", "Buying local food"],
                correct: 2,
                points: 10,
                difficulty: "easy"
            },
            {
                category: "science",
                title: "Astronomy Knowledge",
                text: "Why do we have seasons on Earth?",
                options: ["Distance from the Sun changes", "Earth's axis is tilted", "Solar flares occur", "Moon's gravitational pull"],
                correct: 1,
                points: 12,
                difficulty: "medium"
            },

            // Language Questions (5 questions)
            {
                category: "language",
                title: "Grammar Mastery",
                text: "Choose the correct sentence:",
                options: [
                    "Neither of the students were present",
                    "Neither of the students was present", 
                    "Neither of the student were present",
                    "Neither of the student was present"
                ],
                correct: 1,
                points: 10,
                difficulty: "medium"
            },
            {
                category: "language",
                title: "Vocabulary Usage",
                text: "Which word best completes the sentence: 'His _____ personality made him popular among his peers.'",
                options: ["gregarious", "taciturn", "morose", "reticent"],
                correct: 0,
                points: 12,
                difficulty: "medium"
            },
            {
                category: "language",
                title: "Reading Comprehension",
                text: "What is the main purpose of a thesis statement in an essay?",
                options: [
                    "To conclude the essay",
                    "To provide examples", 
                    "To state the main argument",
                    "To introduce background information"
                ],
                correct: 2,
                points: 10,
                difficulty: "easy"
            },
            {
                category: "language",
                title: "Literary Analysis",
                text: "What literary device is used in: 'The wind whispered through the trees'?",
                options: ["Metaphor", "Simile", "Personification", "Alliteration"],
                correct: 2,
                points: 10,
                difficulty: "easy"
            },
            {
                category: "language",
                title: "Writing Skills",
                text: "Which transition word best shows contrast?",
                options: ["Furthermore", "However", "Therefore", "Similarly"],
                correct: 1,
                points: 8,
                difficulty: "easy"
            },

            // Critical Thinking Questions (5 questions)
            {
                category: "criticalThinking",
                title: "Logical Reasoning",
                text: "All roses are flowers. Some flowers are red. Therefore:",
                options: [
                    "All roses are red",
                    "Some roses might be red", 
                    "No roses are red",
                    "All flowers are roses"
                ],
                correct: 1,
                points: 15,
                difficulty: "hard"
            },
            {
                category: "criticalThinking",
                title: "Problem Analysis",
                text: "A company's sales dropped 20% this quarter. What should be the FIRST step in addressing this?",
                options: [
                    "Fire the sales team",
                    "Reduce product prices",
                    "Analyze the causes of the decline",
                    "Increase marketing budget"
                ],
                correct: 2,
                points: 12,
                difficulty: "medium"
            },
            {
                category: "criticalThinking",
                title: "Pattern Recognition",
                text: "What comes next in the sequence: 2, 6, 12, 20, 30, ?",
                options: ["40", "42", "44", "46"],
                correct: 1,
                points: 15,
                difficulty: "hard"
            },
            {
                category: "criticalThinking",
                title: "Decision Making",
                text: "You have limited budget for a school project. What's the best approach?",
                options: [
                    "Choose the cheapest materials",
                    "Prioritize based on project requirements",
                    "Ask for more money",
                    "Reduce project scope significantly"
                ],
                correct: 1,
                points: 12,
                difficulty: "medium"
            },
            {
                category: "criticalThinking",
                title: "Cause and Effect",
                text: "If students perform poorly on a test, what's the most likely primary cause to investigate first?",
                options: [
                    "Student laziness",
                    "Test difficulty level",
                    "Teaching effectiveness",
                    "Classroom environment"
                ],
                correct: 2,
                points: 12,
                difficulty: "medium"
            },

            // Creativity Questions (5 questions)
            {
                category: "creativity",
                title: "Creative Problem Solving",
                text: "You need to organize a school event with no budget. What's your most creative solution?",
                options: [
                    "Cancel the event",
                    "Partner with local businesses for sponsorship",
                    "Charge high entry fees",
                    "Use only school resources"
                ],
                correct: 1,
                points: 12,
                difficulty: "medium"
            },
            {
                category: "creativity",
                title: "Innovation Thinking",
                text: "How would you improve the design of a standard classroom?",
                options: [
                    "Add more desks",
                    "Create flexible, collaborative spaces",
                    "Install bigger windows",
                    "Use brighter paint colors"
                ],
                correct: 1,
                points: 15,
                difficulty: "medium"
            },
            {
                category: "creativity",
                title: "Alternative Uses",
                text: "What's the most creative use for a paper clip?",
                options: [
                    "Hold papers together",
                    "Create a small sculpture",
                    "Use as a zipper pull replacement",
                    "All of the above show creativity"
                ],
                correct: 3,
                points: 10,
                difficulty: "easy"
            },
            {
                category: "creativity",
                title: "Artistic Expression",
                text: "What makes a piece of art truly impactful?",
                options: [
                    "Expensive materials",
                    "Technical perfection",
                    "Emotional connection with viewers",
                    "Following traditional rules"
                ],
                correct: 2,
                points: 10,
                difficulty: "easy"
            },
            {
                category: "creativity",
                title: "Original Thinking",
                text: "If you could invent a new school subject, what would be most valuable for students' future?",
                options: [
                    "Advanced memorization techniques",
                    "Emotional intelligence and life skills",
                    "More mathematics variations",
                    "Traditional history expansion"
                ],
                correct: 1,
                points: 12,
                difficulty: "medium"
            }
        ];

        this.badgeDefinitions = [
            { id: 'first_question', name: 'Getting Started', icon: '🎯', description: 'Answered your first question' },
            { id: 'streak_3', name: 'Hot Streak', icon: '🔥', description: 'Got 3 questions in a row!' },
            { id: 'streak_5', name: 'On Fire', icon: '🌋', description: 'Got 5 questions in a row!' },
            { id: 'lightning_fast', name: 'Lightning Fast', icon: '⚡', description: 'Answered 5 questions under 30 seconds each' },
            { id: 'math_master', name: 'Math Master', icon: '📊', description: 'Excelled in mathematics' },
            { id: 'science_star', name: 'Science Star', icon: '🔬', description: 'Outstanding science performance' },
            { id: 'language_lover', name: 'Language Lover', icon: '📚', description: 'Great language skills' },
            { id: 'critical_thinker', name: 'Critical Thinker', icon: '🧠', description: 'Excellent critical thinking' },
            { id: 'creative_genius', name: 'Creative Genius', icon: '🎨', description: 'Amazing creativity' },
            { id: 'perfect_score', name: 'Perfectionist', icon: '⭐', description: 'Got a perfect score' },
            { id: 'speed_demon', name: 'Speed Demon', icon: '⚡', description: 'Completed assessment quickly' },
            { id: 'persistent', name: 'Persistent', icon: '💪', description: 'Completed full assessment' }
        ];
    }

    startAssessment() {
        this.startTime = new Date();
        document.getElementById('welcomeScreen').classList.add('hidden');
        document.getElementById('assessmentScreen').classList.remove('hidden');
        this.startTimer();
        this.displayQuestion();
        this.awardBadge('first_question');
        this.showMotivationalMessage("🚀 Let's discover your superpowers!");
    }
    
    startTimer() {
        this.timerInterval = setInterval(() => {
            const elapsed = Math.floor((new Date() - this.startTime) / 1000);
            const minutes = Math.floor(elapsed / 60);
            const seconds = elapsed % 60;
            document.getElementById('timeElapsed').textContent = `${minutes}:${seconds.toString().padStart(2, '0')}`;
        }, 1000);
    }

    displayQuestion() {
        const question = this.questions[this.currentQuestion];
        
        // Add celebration effect for new question
        const questionCard = document.getElementById('questionCard');
        questionCard.classList.remove('question-card');
        setTimeout(() => questionCard.classList.add('question-card'), 50);
        
        document.getElementById('categoryBadge').textContent = this.formatCategory(question.category);
        document.getElementById('categoryBadge').className = `px-3 py-1 rounded-full text-sm font-medium mb-2 ${this.getCategoryColor(question.category)}`;
        document.getElementById('questionTitle').textContent = question.title;
        document.getElementById('questionText').textContent = question.text;
        
        // Enhanced points display with streak bonus
        const basePoints = question.points;
        const streakBonus = this.streak >= 3 ? Math.floor(basePoints * 0.5) : 0;
        const totalPoints = basePoints + streakBonus;
        
        document.getElementById('questionPoints').textContent = `+${totalPoints}`;
        
        if (streakBonus > 0) {
            document.getElementById('bonusPoints').style.display = 'block';
            document.getElementById('bonusPoints').textContent = `🎯 +${streakBonus} Streak Bonus!`;
        } else {
            document.getElementById('bonusPoints').style.display = 'none';
        }
        
        // Display difficulty
        this.displayDifficulty(question.difficulty);
        
        // Update progress
        const progress = ((this.currentQuestion + 1) / this.questions.length) * 100;
        document.getElementById('progressBar').style.width = progress + '%';
        document.getElementById('progressText').textContent = `${this.currentQuestion + 1}/${this.questions.length} Questions`;
        document.getElementById('percentageComplete').textContent = Math.round(progress) + '%';
        
        // Display options
        const container = document.getElementById('optionsContainer');
        container.innerHTML = '';
        
        question.options.forEach((option, index) => {
            const button = document.createElement('button');
            button.className = 'w-full text-left p-4 border-2 border-gray-200 rounded-lg hover:border-indigo-300 hover:bg-indigo-50 transition-all';
            button.innerHTML = `
                <div class="flex items-center">
                    <div class="w-6 h-6 border-2 border-gray-300 rounded-full mr-3 flex items-center justify-center">
                        <div class="w-3 h-3 bg-indigo-600 rounded-full hidden option-dot"></div>
                    </div>
                    <span class="text-gray-700">${option}</span>
                </div>
            `;
            button.onclick = () => this.selectOption(index, button);
            container.appendChild(button);
        });
        
        // Update navigation buttons
        document.getElementById('prevBtn').disabled = this.currentQuestion === 0;
        document.getElementById('nextBtn').disabled = true;
        const nextBtn = document.getElementById('nextBtn');
        if (this.currentQuestion === this.questions.length - 1) {
            nextBtn.innerHTML = '<i class="fas fa-flag-checkered mr-2"></i>Finish Assessment';
            nextBtn.classList.add('pulse-glow');
        } else {
            nextBtn.innerHTML = 'Next <i class="fas fa-arrow-right ml-2"></i>';
            nextBtn.classList.remove('pulse-glow');
        }
        
        this.updateStatsDisplay();
        this.updateNextAchievement();
    }
    
    displayDifficulty(difficulty) {
        const container = document.getElementById('difficultyIndicator');
        const textEl = document.getElementById('difficultyText');
        
        container.innerHTML = '';
        
        const stars = difficulty === 'easy' ? 1 : difficulty === 'medium' ? 2 : 3;
        const colors = difficulty === 'easy' ? 'text-green-500' : difficulty === 'medium' ? 'text-yellow-500' : 'text-red-500';
        
        for (let i = 0; i < 3; i++) {
            const star = document.createElement('i');
            star.className = `fas fa-star ${i < stars ? colors : 'text-gray-300'}`;
            container.appendChild(star);
        }
        
        textEl.textContent = difficulty.charAt(0).toUpperCase() + difficulty.slice(1);
        textEl.className = `text-sm ${colors.replace('text-', 'text-')}`;
    }
    
    updateStatsDisplay() {
        document.getElementById('correctAnswers').textContent = this.correctAnswers;
        document.getElementById('currentStreak').textContent = this.streak;
        document.getElementById('currentLevel').textContent = this.level;
        
        // Update header displays
        document.getElementById('streakCount').textContent = this.streak + ' Streak';
        document.getElementById('levelDisplay').textContent = `Level ${this.level}`;
        
        // Show/hide streak display
        const streakContainer = document.getElementById('streakContainer');
        if (this.streak >= 2) {
            streakContainer.style.display = 'block';
            if (this.streak >= 5) {
                streakContainer.classList.add('pulse-glow');
            }
        } else {
            streakContainer.style.display = 'none';
            streakContainer.classList.remove('pulse-glow');
        }
    }
    
    updateNextAchievement() {
        // Find next achievable badge
        const nextBadges = [
            { id: 'streak_3', name: 'Hot Streak', progress: this.streak, target: 3 },
            { id: 'streak_5', name: 'On Fire', progress: this.streak, target: 5 },
            { id: 'math_master', name: 'Math Master', progress: this.getSkillPercentage('mathematics'), target: 80 },
            { id: 'science_star', name: 'Science Star', progress: this.getSkillPercentage('science'), target: 80 }
        ];
        
        const availableBadge = nextBadges.find(badge => 
            !this.badges.includes(badge.id) && badge.progress < badge.target
        );
        
        if (availableBadge) {
            document.getElementById('nextBadgeName').textContent = availableBadge.name;
            document.getElementById('nextBadgeProgress').textContent = `${Math.min(availableBadge.progress, availableBadge.target)}/${availableBadge.target}`;
            
            const percentage = (availableBadge.progress / availableBadge.target) * 100;
            document.getElementById('nextBadgeBar').style.width = Math.min(percentage, 100) + '%';
        }
    }

    selectOption(optionIndex, buttonElement) {
        // Clear previous selections
        document.querySelectorAll('#optionsContainer button').forEach(btn => {
            btn.classList.remove('border-indigo-500', 'bg-indigo-100');
            btn.querySelector('.option-dot').classList.add('hidden');
        });
        
        // Highlight selected option
        buttonElement.classList.add('border-indigo-500', 'bg-indigo-100');
        buttonElement.querySelector('.option-dot').classList.remove('hidden');
        
        // Store answer
        this.answers[this.currentQuestion] = optionIndex;
        
        // Enable next button
        document.getElementById('nextBtn').disabled = false;
    }

    nextQuestion() {
        const question = this.questions[this.currentQuestion];
        const selectedAnswer = this.answers[this.currentQuestion];
        const isCorrect = selectedAnswer === question.correct;
        
        // Enhanced scoring with streak bonuses
        if (isCorrect) {
            this.correctAnswers++;
            this.streak++;
            
            const basePoints = question.points;
            const streakBonus = this.streak >= 3 ? Math.floor(basePoints * 0.5) : 0;
            const totalPoints = basePoints + streakBonus;
            
            this.score += totalPoints;
            this.totalPoints += totalPoints;
            this.skills[question.category] += totalPoints;
            
            // Update personality traits based on question type
            this.updatePersonalityTraits(question.category, true);
            
            // Show enhanced point animation
            this.showPointsAnimation(totalPoints, streakBonus > 0);
            
            // Check for streak badges
            if (this.streak === 3) this.awardBadge('streak_3');
            if (this.streak === 5) this.awardBadge('streak_5');
            
            // Show celebration for long streaks
            if (this.streak >= 5) {
                this.showCelebrationEffect();
            }
            
            // Random motivational message for correct answers
            if (Math.random() < 0.7) {
                const message = this.motivationalMessages[Math.floor(Math.random() * this.motivationalMessages.length)];
                this.showMotivationalMessage(message);
            }
        } else {
            this.streak = 0;
            this.updatePersonalityTraits(question.category, false);
            this.showEncouragementMessage();
        }
        
        // Level up logic
        const newLevel = Math.floor(this.totalPoints / 50) + 1;
        if (newLevel > this.level) {
            this.level = newLevel;
            this.showLevelUpAnimation();
        }
        
        // Check for skill-specific badges
        this.checkSkillBadges();
        
        this.currentQuestion++;
        
        if (this.currentQuestion < this.questions.length) {
            // Add delay for visual feedback
            setTimeout(() => {
                this.displayQuestion();
            }, isCorrect ? 1500 : 1000);
        } else {
            setTimeout(() => {
                this.finishAssessment();
            }, 2000);
        }
        
        // Update header points
        document.getElementById('totalPoints').textContent = this.totalPoints + ' Points';
    }
    
    updatePersonalityTraits(category, isCorrect) {
        const traitMap = {
            mathematics: 'analytical',
            science: 'analytical',
            language: 'creative',
            criticalThinking: 'practical',
            creativity: 'intuitive'
        };
        
        const trait = traitMap[category];
        if (trait && isCorrect) {
            this.personalityTraits[trait] += 1;
        }
    }
    
    showMotivationalMessage(message) {
        const messageEl = document.getElementById('motivationalMessage');
        messageEl.textContent = message;
        messageEl.style.display = 'block';
        messageEl.classList.add('motivational-shake');
        
        setTimeout(() => {
            messageEl.style.display = 'none';
            messageEl.classList.remove('motivational-shake');
        }, 3000);
    }
    
    showEncouragementMessage() {
        const encouragements = [
            "💪 No worries! Learning is a journey!",
            "🌟 Every mistake is a step forward!",
            "🚀 You'll get the next one!",
            "💝 Keep your head up, champion!",
            "🎯 Stay focused, you've got this!"
        ];
        
        const message = encouragements[Math.floor(Math.random() * encouragements.length)];
        this.showMotivationalMessage(message);
    }
    
    showCelebrationEffect() {
        // Create floating hearts effect
        for (let i = 0; i < 5; i++) {
            setTimeout(() => {
                const heart = document.createElement('div');
                heart.innerHTML = ['❤️', '🎉', '⭐', '🎊', '💎'][i];
                heart.className = 'floating-hearts text-2xl';
                heart.style.left = Math.random() * window.innerWidth + 'px';
                heart.style.top = window.innerHeight - 100 + 'px';
                document.body.appendChild(heart);
                
                setTimeout(() => heart.remove(), 3000);
            }, i * 200);
        }
    }
    
    showLevelUpAnimation() {
        const levelEl = document.getElementById('currentLevel');
        levelEl.classList.add('level-up', 'celebration');
        
        // Show level up notification
        const notification = document.createElement('div');
        notification.className = 'fixed top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 bg-purple-600 text-white px-8 py-4 rounded-lg shadow-xl z-50 level-up';
        notification.innerHTML = `
            <div class="text-center">
                <div class="text-3xl mb-2">🎊</div>
                <div class="text-xl font-bold">LEVEL UP!</div>
                <div class="text-sm">You reached Level ${this.level}!</div>
            </div>
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
            levelEl.classList.remove('level-up', 'celebration');
        }, 3000);
    }
    
    getSkillPercentage(skill) {
        const maxSkillScore = this.questions
            .filter(q => q.category === skill)
            .reduce((sum, q) => sum + q.points, 0);
        return maxSkillScore > 0 ? Math.round((this.skills[skill] / maxSkillScore) * 100) : 0;
    }

    previousQuestion() {
        if (this.currentQuestion > 0) {
            this.currentQuestion--;
            this.displayQuestion();
            
            // Restore previous answer if exists
            if (this.answers[this.currentQuestion] !== undefined) {
                const selectedIndex = this.answers[this.currentQuestion];
                const buttons = document.querySelectorAll('#optionsContainer button');
                this.selectOption(selectedIndex, buttons[selectedIndex]);
            }
        }
    }

    finishAssessment() {
        this.endTime = new Date();
        const timeTaken = (this.endTime - this.startTime) / 1000; // seconds
        
        // Clear timer
        if (this.timerInterval) {
            clearInterval(this.timerInterval);
        }
        
        // Award completion badge
        this.awardBadge('persistent');
        
        // Award speed badge if completed quickly (less than 8 minutes)
        if (timeTaken < 480) {
            this.awardBadge('speed_demon');
        }
        
        // Award lightning fast badge for consistently quick answers
        if (timeTaken < 300) { // Less than 5 minutes total
            this.awardBadge('lightning_fast');
        }
        
        // Award perfect score badge
        const maxPossibleScore = this.questions.reduce((sum, q) => sum + q.points, 0);
        if (this.score === maxPossibleScore) {
            this.awardBadge('perfect_score');
        }
        
        // Final celebration
        this.showCelebrationEffect();
        
        setTimeout(() => {
            this.showResults();
        }, 2000);
    }

    showResults() {
        console.log('showResults() called');
        console.log('Current skills:', this.skills);
        console.log('Current score:', this.score);
        console.log('Current badges:', this.badges);
        
        document.getElementById('assessmentScreen').classList.add('hidden');
        document.getElementById('resultsScreen').classList.remove('hidden');
        
        // Calculate overall percentage
        const maxPossibleScore = this.questions.reduce((sum, q) => sum + q.points, 0);
        const percentage = Math.round((this.score / maxPossibleScore) * 100);
        
        console.log('Max possible score:', maxPossibleScore);
        console.log('Percentage:', percentage);
        
        // Update result displays with personality type
        document.getElementById('finalScore').textContent = this.score;
        document.getElementById('finalBadges').textContent = this.badges.length;
        document.getElementById('finalPercentage').textContent = percentage + '%';
        
        // Add personality type to results
        console.log('Calling displayPersonalityType()');
        this.displayPersonalityType();
        
        // Show skill breakdown
        console.log('Calling displaySkillBreakdown()');
        this.displaySkillBreakdown();
        
        // Generate recommendations
        console.log('Calling generateRecommendations()');
        this.generateRecommendations();
        
        // Add celebration for high scores
        if (percentage >= 80) {
            setTimeout(() => this.showCelebrationEffect(), 1000);
        }
    }
    
    displayPersonalityType() {
        console.log('displayPersonalityType() called');
        console.log('Personality traits:', this.personalityTraits);
        
        const dominant = Object.entries(this.personalityTraits)
            .reduce((a, b) => this.personalityTraits[a[0]] > this.personalityTraits[b[0]] ? a : b);
        
        console.log('Dominant personality trait:', dominant);
        
        const personalityTypes = {
            analytical: {
                name: "The Analytical Thinker 🧮",
                description: "You excel at breaking down complex problems and thinking logically. You're detail-oriented and methodical in your approach.",
                icon: "🧮",
                careers: ["Data Scientist", "Engineer", "Researcher", "Financial Analyst"]
            },
            creative: {
                name: "The Creative Innovator 🎨",
                description: "You think outside the box and bring fresh perspectives to challenges. You're imaginative and expressive.",
                icon: "🎨",
                careers: ["Designer", "Writer", "Artist", "Marketing Specialist"]
            },
            practical: {
                name: "The Practical Problem-Solver 🔧",
                description: "You focus on real-world solutions and enjoy hands-on challenges. You're resourceful and results-oriented.",
                icon: "🔧",
                careers: ["Project Manager", "Consultant", "Operations Manager", "Entrepreneur"]
            },
            intuitive: {
                name: "The Intuitive Visionary 🔮",
                description: "You have strong instincts and can see the big picture. You're empathetic and understand complex relationships.",
                icon: "🔮",
                careers: ["Counselor", "Teacher", "Social Worker", "UX Designer"]
            }
        };
        
        const personality = personalityTypes[dominant[0]];
        console.log('Selected personality:', personality);
        
        // Add personality section to results
        const resultsContainer = document.querySelector('#resultsScreen .card');
        console.log('Results container:', resultsContainer);
        
        if (!resultsContainer) {
            console.error('Results container not found!');
            return;
        }
        
        const personalitySection = document.createElement('div');
        personalitySection.className = 'mb-8 p-6 bg-gradient-to-r from-purple-50 to-pink-50 rounded-xl border border-purple-200';
        personalitySection.innerHTML = `
            <div class="text-center mb-4">
                <div class="text-4xl mb-2">${personality.icon}</div>
                <h3 class="text-2xl font-bold text-purple-800 mb-2">${personality.name}</h3>
                <p class="text-purple-600">${personality.description}</p>
            </div>
            <div class="mt-4">
                <h4 class="font-semibold text-purple-700 mb-2">💼 Perfect Career Matches:</h4>
                <div class="flex flex-wrap gap-2 justify-center">
                    ${personality.careers.map(career => 
                        `<span class="bg-purple-100 text-purple-700 px-3 py-1 rounded-full text-sm">${career}</span>`
                    ).join('')}
                </div>
            </div>
        `;
        
        // Insert after score summary
        const scoreSection = resultsContainer.querySelector('.grid.md\\:grid-cols-3');
        console.log('Score section:', scoreSection);
        
        if (scoreSection && scoreSection.parentNode) {
            scoreSection.parentNode.insertBefore(personalitySection, scoreSection.nextSibling);
            console.log('Personality section added successfully');
        } else {
            console.error('Score section or parent not found, appending to results container');
            resultsContainer.appendChild(personalitySection);
        }
    }

    displaySkillBreakdown() {
        console.log('displaySkillBreakdown() called');
        const container = document.getElementById('skillBreakdown');
        console.log('Skill breakdown container:', container);
        
        if (!container) {
            console.error('Skill breakdown container not found!');
            return;
        }
        
        container.innerHTML = '';
        
        Object.entries(this.skills).forEach(([skill, score]) => {
            const maxSkillScore = this.questions
                .filter(q => q.category === skill)
                .reduce((sum, q) => sum + q.points, 0);
            
            const percentage = maxSkillScore > 0 ? Math.round((score / maxSkillScore) * 100) : 0;
            
            console.log(`Skill: ${skill}, Score: ${score}, Max: ${maxSkillScore}, Percentage: ${percentage}`);
            
            const skillDiv = document.createElement('div');
            skillDiv.innerHTML = `
                <div class="flex justify-between items-center mb-2">
                    <span class="font-semibold text-gray-700 dark:text-gray-200">${this.formatCategory(skill)}</span>
                    <span class="text-sm text-gray-500 dark:text-gray-400">${percentage}%</span>
                </div>
                <div class="bg-gray-200 dark:bg-gray-700 rounded-full h-3">
                    <div class="progress-bar bg-gradient-to-r ${this.getSkillGradient(skill)} h-3 rounded-full" style="width: ${percentage}%"></div>
                </div>
            `;
            container.appendChild(skillDiv);
        });
        
        console.log('Skill breakdown completed');
    }

    generateRecommendations() {
        console.log('generateRecommendations() called');
        const container = document.getElementById('recommendationsContainer');
        console.log('Recommendations container:', container);
        
        if (!container) {
            console.error('Recommendations container not found!');
            return;
        }
        
        container.innerHTML = '';
        
        // Find strongest and weakest skills
        const skillPercentages = Object.entries(this.skills).map(([skill, score]) => {
            const maxSkillScore = this.questions
                .filter(q => q.category === skill)
                .reduce((sum, q) => sum + q.points, 0);
            return {
                skill,
                percentage: maxSkillScore > 0 ? (score / maxSkillScore) * 100 : 0
            };
        });
        
        skillPercentages.sort((a, b) => b.percentage - a.percentage);
        const strongest = skillPercentages[0];
        const weakest = skillPercentages[skillPercentages.length - 1];
        
        console.log('Strongest skill:', strongest);
        console.log('Weakest skill:', weakest);
        
        const recommendations = this.getRecommendationsForSkills(strongest.skill, weakest.skill);
        console.log('Generated recommendations:', recommendations);
        
        // Add motivational header based on performance
        const maxPossibleScore = this.questions.reduce((sum, q) => sum + q.points, 0);
        const percentage = Math.round((this.score / maxPossibleScore) * 100);
        
        let motivationalHeader = '';
        if (percentage >= 90) {
            motivationalHeader = '🎆 Outstanding Performance! You\'re ready to conquer the world!';
        } else if (percentage >= 80) {
            motivationalHeader = '🌟 Excellent work! You have strong potential across multiple areas!';
        } else if (percentage >= 70) {
            motivationalHeader = '💪 Great job! You\'re building solid foundations for your future!';
        } else if (percentage >= 60) {
            motivationalHeader = '🌱 Good start! There\'s lots of room to grow and improve!';
        } else {
            motivationalHeader = '🚀 Every expert was once a beginner! Let\'s build your skills together!';
        }
        
        // Add motivational message
        const motivationalDiv = document.createElement('div');
        motivationalDiv.className = 'mb-6 p-4 bg-blue-50 dark:bg-blue-500/10 border-l-4 border-blue-400 rounded';
        motivationalDiv.innerHTML = `
            <p class="text-blue-800 dark:text-blue-300 font-semibold text-center">${motivationalHeader}</p>
        `;
        container.parentNode.insertBefore(motivationalDiv, container);
        
        recommendations.forEach((rec, index) => {
            const recDiv = document.createElement('div');
            const colors = [
                'bg-blue-50 dark:bg-blue-500/10 border-l-4 border-blue-400',
                'bg-green-50 dark:bg-green-500/10 border-l-4 border-green-400', 
                'bg-purple-50 dark:bg-purple-500/10 border-l-4 border-purple-400',
                'bg-yellow-50 dark:bg-yellow-500/10 border-l-4 border-yellow-400',
                'bg-pink-50 dark:bg-pink-500/10 border-l-4 border-pink-400'
            ];
            const textColors = [
                'text-blue-800 dark:text-blue-300',
                'text-green-800 dark:text-green-300',
                'text-purple-800 dark:text-purple-300', 
                'text-yellow-800 dark:text-yellow-300',
                'text-pink-800 dark:text-pink-300'
            ];
            const bgColors = [
                'bg-blue-100 dark:bg-blue-500/20 text-blue-800 dark:text-blue-200',
                'bg-green-100 dark:bg-green-500/20 text-green-800 dark:text-green-200',
                'bg-purple-100 dark:bg-purple-500/20 text-purple-800 dark:text-purple-200',
                'bg-yellow-100 dark:bg-yellow-500/20 text-yellow-800 dark:text-yellow-200', 
                'bg-pink-100 dark:bg-pink-500/20 text-pink-800 dark:text-pink-200'
            ];
            
            recDiv.className = `${colors[index % colors.length]} p-4 rounded skill-card`;
            recDiv.innerHTML = `
                <div class="flex items-start">
                    <div class="text-2xl mr-3">${rec.icon}</div>
                    <div>
                        <h4 class="font-semibold ${textColors[index % textColors.length]}">${rec.title}</h4>
                        <p class="text-gray-600 dark:text-gray-300 mt-1">${rec.description}</p>
                        <div class="mt-2">
                            <span class="inline-block ${bgColors[index % bgColors.length]} px-2 py-1 rounded text-sm">${rec.category}</span>
                        </div>
                    </div>
                </div>
            `;
            container.appendChild(recDiv);
        });
    }

    getRecommendationsForSkills(strongest, weakest) {
        const recommendations = [];
        
        // Career recommendations based on strongest skill
        const careerRecs = {
            mathematics: [
                { title: "Consider Engineering or Data Science", description: "Your strong math skills make you well-suited for engineering, data analysis, or computer science careers.", icon: "🔧", category: "Career Path" },
                { title: "Explore Financial Services", description: "Banking, accounting, and investment fields value strong mathematical abilities.", icon: "💰", category: "Career Path" }
            ],
            science: [
                { title: "Pursue STEM Fields", description: "Consider careers in research, medicine, environmental science, or biotechnology.", icon: "🔬", category: "Career Path" },
                { title: "Look into Healthcare", description: "Your science aptitude could lead to success in medical or healthcare professions.", icon: "⚕️", category: "Career Path" }
            ],
            language: [
                { title: "Explore Communication Careers", description: "Journalism, writing, teaching, or public relations could be great fits.", icon: "📝", category: "Career Path" },
                { title: "Consider International Relations", description: "Your language skills could open doors to diplomacy or international business.", icon: "🌍", category: "Career Path" }
            ],
            criticalThinking: [
                { title: "Law and Legal Services", description: "Your analytical thinking skills are perfect for legal careers or consulting.", icon: "⚖️", category: "Career Path" },
                { title: "Management and Strategy", description: "Business management, consulting, or strategic planning roles suit your thinking style.", icon: "📊", category: "Career Path" }
            ],
            creativity: [
                { title: "Arts and Design", description: "Consider careers in graphic design, marketing, arts, or entertainment.", icon: "🎨", category: "Career Path" },
                { title: "Innovation Roles", description: "Product development, user experience design, or creative direction could be perfect.", icon: "💡", category: "Career Path" }
            ]
        };
        
        // Improvement recommendations based on weakest skill
        const improvementRecs = {
            mathematics: [
                { title: "Practice Mathematical Problem Solving", description: "Use apps like Khan Academy or Brilliant to strengthen your math skills daily.", icon: "📱", category: "Skill Development" }
            ],
            science: [
                { title: "Engage with Science Content", description: "Watch science documentaries, visit museums, or join science clubs to build interest.", icon: "🎬", category: "Skill Development" }
            ],
            language: [
                { title: "Read More Regularly", description: "Develop a daily reading habit with diverse materials to improve language skills.", icon: "📖", category: "Skill Development" }
            ],
            criticalThinking: [
                { title: "Practice Logic Puzzles", description: "Solve puzzles, play strategy games, and engage in debates to sharpen thinking skills.", icon: "🧩", category: "Skill Development" }
            ],
            creativity: [
                { title: "Explore Creative Outlets", description: "Try new art forms, brainstorming exercises, or creative writing to boost creativity.", icon: "🖌️", category: "Skill Development" }
            ]
        };
        
        // Add career recommendations
        if (careerRecs[strongest]) {
            recommendations.push(...careerRecs[strongest]);
        }
        
        // Add improvement recommendations
        if (improvementRecs[weakest] && weakest !== strongest) {
            recommendations.push(...improvementRecs[weakest]);
        }
        
        // Add general recommendations
        recommendations.push(
            { title: "Develop Well-Rounded Skills", description: "Continue building all skill areas for maximum career flexibility.", icon: "🎯", category: "General Advice" },
            { title: "Seek Mentorship", description: "Find mentors in fields that interest you for guidance and career insights.", icon: "👥", category: "General Advice" }
        );
        
        return recommendations;
    }

    awardBadge(badgeId) {
        if (!this.badges.includes(badgeId)) {
            this.badges.push(badgeId);
            const badge = this.badgeDefinitions.find(b => b.id === badgeId);
            
            if (badge) {
                this.showBadgeAnimation(badge);
                this.updateBadgeDisplay();
            }
        }
    }

    showBadgeAnimation(badge) {
        // Create floating badge animation
        const badgeEl = document.createElement('div');
        badgeEl.className = 'fixed top-20 right-4 bg-yellow-100 border-2 border-yellow-400 rounded-lg p-4 shadow-lg badge-animation z-50';
        badgeEl.innerHTML = `
            <div class="text-center">
                <div class="text-3xl mb-2">${badge.icon}</div>
                <div class="font-bold text-yellow-800">Badge Earned!</div>
                <div class="text-sm text-yellow-700">${badge.name}</div>
            </div>
        `;
        
        document.body.appendChild(badgeEl);
        
        setTimeout(() => {
            badgeEl.remove();
        }, 3000);
    }

    showPointsAnimation(points, hasBonus = false) {
        const pointsEl = document.createElement('div');
        const bgColor = hasBonus ? 'bg-gradient-to-r from-yellow-400 to-orange-500' : 'bg-green-100 border-2 border-green-400';
        const textColor = hasBonus ? 'text-white' : 'text-green-800';
        
        pointsEl.className = `fixed top-20 left-4 ${bgColor} rounded-lg p-4 shadow-lg badge-animation z-50`;
        pointsEl.innerHTML = `
            <div class="text-center">
                <div class="text-2xl font-bold ${textColor}">+${points}</div>
                <div class="text-sm ${hasBonus ? 'text-yellow-100' : 'text-green-700'}">
                    ${hasBonus ? '🔥 Streak Bonus!' : 'Points Earned!'}
                </div>
            </div>
        `;
        
        document.body.appendChild(pointsEl);
        
        setTimeout(() => {
            pointsEl.remove();
        }, 2000);
    }

    updateBadgeDisplay() {
        const container = document.getElementById('badgesList');
        container.innerHTML = '';
        
        this.badges.forEach(badgeId => {
            const badge = this.badgeDefinitions.find(b => b.id === badgeId);
            if (badge) {
                const badgeEl = document.createElement('div');
                badgeEl.className = 'bg-yellow-100 border-2 border-yellow-400 rounded-lg p-3 text-center min-w-20';
                badgeEl.innerHTML = `
                    <div class="text-2xl mb-1">${badge.icon}</div>
                    <div class="text-xs font-semibold text-yellow-800">${badge.name}</div>
                `;
                badgeEl.title = badge.description;
                container.appendChild(badgeEl);
            }
        });
        
        document.getElementById('badgeCount').textContent = this.badges.length + ' Badges';
    }

    checkSkillBadges() {
        Object.entries(this.skills).forEach(([skill, score]) => {
            const maxSkillScore = this.questions
                .filter(q => q.category === skill)
                .reduce((sum, q) => sum + q.points, 0);
            
            const percentage = maxSkillScore > 0 ? (score / maxSkillScore) * 100 : 0;
            
            // Award badge if skill performance is above 80%
            if (percentage >= 80) {
                const badgeMap = {
                    mathematics: 'math_master',
                    science: 'science_star',
                    language: 'language_lover',
                    criticalThinking: 'critical_thinker',
                    creativity: 'creative_genius'
                };
                
                if (badgeMap[skill]) {
                    this.awardBadge(badgeMap[skill]);
                }
            }
        });
    }

    formatCategory(category) {
        const categoryNames = {
            mathematics: 'Mathematics',
            science: 'Science',
            language: 'Language Arts',
            criticalThinking: 'Critical Thinking',
            creativity: 'Creativity'
        };
        return categoryNames[category] || category;
    }

    getCategoryColor(category) {
        const colors = {
            mathematics: 'bg-blue-100 text-blue-800',
            science: 'bg-green-100 text-green-800',
            language: 'bg-purple-100 text-purple-800',
            criticalThinking: 'bg-red-100 text-red-800',
            creativity: 'bg-yellow-100 text-yellow-800'
        };
        return colors[category] || 'bg-gray-100 text-gray-800';
    }

    getSkillGradient(skill) {
        const gradients = {
            mathematics: 'from-blue-400 to-blue-600',
            science: 'from-green-400 to-green-600',
            language: 'from-purple-400 to-purple-600',
            criticalThinking: 'from-red-400 to-red-600',
            creativity: 'from-yellow-400 to-yellow-600'
        };
        return gradients[skill] || 'from-gray-400 to-gray-600';
    }
}

// Global instance
const assessment = new SkillAssessment();

// Make assessment globally available
window.assessment = assessment;

// Global functions for UI interaction
function startAssessment() {
    assessment.startAssessment();
}

function nextQuestion() {
    assessment.nextQuestion();
}

function previousQuestion() {
    assessment.previousQuestion();
}

function downloadResults() {
    const { jsPDF } = window.jspdf;
    const doc = new jsPDF();
    
    // Title
    doc.setFontSize(20);
    doc.text('Skill Assessment Results', 20, 30);
    
    // Summary
    doc.setFontSize(14);
    doc.text(`Total Score: ${assessment.score}`, 20, 50);
    doc.text(`Badges Earned: ${assessment.badges.length}`, 20, 65);
    
    const maxPossibleScore = assessment.questions.reduce((sum, q) => sum + q.points, 0);
    const percentage = Math.round((assessment.score / maxPossibleScore) * 100);
    doc.text(`Overall Performance: ${percentage}%`, 20, 80);
    
    // Skills breakdown
    doc.text('Skill Breakdown:', 20, 100);
    let yPos = 115;
    
    Object.entries(assessment.skills).forEach(([skill, score]) => {
        const maxSkillScore = assessment.questions
            .filter(q => q.category === skill)
            .reduce((sum, q) => sum + q.points, 0);
        const skillPercentage = maxSkillScore > 0 ? Math.round((score / maxSkillScore) * 100) : 0;
        
        doc.text(`${assessment.formatCategory(skill)}: ${skillPercentage}%`, 30, yPos);
        yPos += 15;
    });
    
    // Badges
    if (assessment.badges.length > 0) {
        doc.text('Badges Earned:', 20, yPos + 10);
        yPos += 25;
        
        assessment.badges.forEach(badgeId => {
            const badge = assessment.badgeDefinitions.find(b => b.id === badgeId);
            if (badge) {
                doc.text(`- ${badge.name}: ${badge.description}`, 30, yPos);
                yPos += 10;
            }
        });
    }
    
    // Save the PDF
    doc.save('skill-assessment-results.pdf');
    
    // Also create CSV download
    downloadCSV();
}

function downloadCSV() {
    const csvContent = [];
    
    // Headers
    csvContent.push(['Metric', 'Value']);
    
    // Basic metrics
    csvContent.push(['Total Score', assessment.score]);
    csvContent.push(['Badges Earned', assessment.badges.length]);
    
    const maxPossibleScore = assessment.questions.reduce((sum, q) => sum + q.points, 0);
    const percentage = Math.round((assessment.score / maxPossibleScore) * 100);
    csvContent.push(['Overall Performance (%)', percentage]);
    
    // Skills
    Object.entries(assessment.skills).forEach(([skill, score]) => {
        const maxSkillScore = assessment.questions
            .filter(q => q.category === skill)
            .reduce((sum, q) => sum + q.points, 0);
        const skillPercentage = maxSkillScore > 0 ? Math.round((score / maxSkillScore) * 100) : 0;
        csvContent.push([`${assessment.formatCategory(skill)} (%)`, skillPercentage]);
    });
    
    // Convert to CSV string
    const csvString = csvContent.map(row => row.join(',')).join('\n');
    
    // Download
    const blob = new Blob([csvString], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'skill-assessment-results.csv';
    a.click();
    window.URL.revokeObjectURL(url);
}

function shareResults() {
    document.getElementById('shareModal').classList.remove('hidden');
    document.getElementById('shareModal').classList.add('flex');
}

function closeShareModal() {
    document.getElementById('shareModal').classList.add('hidden');
    document.getElementById('shareModal').classList.remove('flex');
}

function shareToSocial(platform) {
    const maxPossibleScore = assessment.questions.reduce((sum, q) => sum + q.points, 0);
    const percentage = Math.round((assessment.score / maxPossibleScore) * 100);
    
    const shareText = `I just completed my Skill Assessment and scored ${percentage}%! I earned ${assessment.badges.length} badges and discovered my strengths in various skill areas. 🎓 #SkillAssessment #Learning`;
    const shareUrl = window.location.href;
    
    let url;
    
    switch(platform) {
        case 'twitter':
            url = `https://twitter.com/intent/tweet?text=${encodeURIComponent(shareText)}&url=${encodeURIComponent(shareUrl)}`;
            break;
        case 'facebook':
            url = `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(shareUrl)}&quote=${encodeURIComponent(shareText)}`;
            break;
        case 'linkedin':
            url = `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(shareUrl)}&summary=${encodeURIComponent(shareText)}`;
            break;
    }
    
    if (url) {
        window.open(url, '_blank', 'width=600,height=400');
    }
    
    closeShareModal();
}

function copyShareLink() {
    const shareText = `Check out my Skill Assessment results! I scored ${Math.round((assessment.score / assessment.questions.reduce((sum, q) => sum + q.points, 0)) * 100)}% and earned ${assessment.badges.length} badges. Try it yourself: ${window.location.href}`;
    
    navigator.clipboard.writeText(shareText).then(() => {
        alert('Share link copied to clipboard!');
        closeShareModal();
    }).catch(() => {
        // Fallback for older browsers
        const textArea = document.createElement('textarea');
        textArea.value = shareText;
        document.body.appendChild(textArea);
        textArea.select();
        document.execCommand('copy');
        document.body.removeChild(textArea);
        alert('Share text copied to clipboard!');
        closeShareModal();
    });
}

function retakeAssessment() {
    // Reset assessment state
    assessment.currentQuestion = 0;
    assessment.answers = [];
    assessment.score = 0;
    assessment.skills = {
        mathematics: 0,
        science: 0,
        language: 0,
        criticalThinking: 0,
        creativity: 0
    };
    assessment.badges = [];
    assessment.totalPoints = 0;
    assessment.startTime = null;
    assessment.endTime = null;
    assessment.streak = 0;
    assessment.correctAnswers = 0;
    assessment.level = 1;
    assessment.personalityTraits = {
        analytical: 0,
        creative: 0,
        practical: 0,
        intuitive: 0
    };
    
    // Clear timer if running
    if (assessment.timerInterval) {
        clearInterval(assessment.timerInterval);
    }
    
    // Reset UI
    document.getElementById('totalPoints').textContent = '0 Points';
    document.getElementById('badgeCount').textContent = '0 Badges';
    document.getElementById('badgesList').innerHTML = '';
    document.getElementById('streakCount').textContent = '0 Streak';
    document.getElementById('levelDisplay').textContent = 'Level 1';
    document.getElementById('streakContainer').style.display = 'none';
    
    // Remove personality section if it exists
    const personalitySection = document.querySelector('#resultsScreen .bg-gradient-to-r.from-purple-50');
    if (personalitySection) {
        personalitySection.remove();
    }
    
    // Show welcome screen
    document.getElementById('resultsScreen').classList.add('hidden');
    document.getElementById('welcomeScreen').classList.remove('hidden');
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', function() {
    // Add any initialization code here
    console.log('Skill Assessment Application Loaded');
});