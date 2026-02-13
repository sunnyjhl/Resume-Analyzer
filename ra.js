/**
 * Resume Analyzer - JavaScript
 * Handles resume text input, file uploads, API calls, and result display
 */

document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const resumeInput = document.getElementById('resumeInput');
    const fileInput = document.getElementById('fileInput');
    const fileName = document.getElementById('fileName');
    const analyzeBtn = document.getElementById('analyzeBtn');
    const resultsSection = document.getElementById('resultsSection');
    const loadingOverlay = document.getElementById('loadingOverlay');
    const errorToast = document.getElementById('errorToast');
    const errorMessage = document.getElementById('errorMessage');

    // Result elements
    const scoreNumber = document.getElementById('scoreNumber');
    const scoreCategory = document.getElementById('scoreCategory');
    const matchedKeywordsEl = document.getElementById('matchedKeywords');
    const wordCountEl = document.getElementById('wordCount');
    const keywordDensityEl = document.getElementById('keywordDensity');
    const keywordsFoundEl = document.getElementById('keywordsFound');
    const missingKeywordsEl = document.getElementById('missingKeywords');
    const tipsList = document.getElementById('tipsList');

    // Character and word count
    const charCount = document.getElementById('charCount');
    const wordCountEl2 = document.getElementById('wordCount');

    // API Configuration
    const API_URL = 'http://localhost:5000/analyze';

    // ========================================
    // Event Listeners
    // ========================================

    // Textarea input handler
    resumeInput.addEventListener('input', handleTextInput);

    // File input handler
    fileInput.addEventListener('change', handleFileUpload);

    // Analyze button handler
    analyzeBtn.addEventListener('click', analyzeResume);

    // Enter key to analyze (Ctrl/Cmd + Enter)
    resumeInput.addEventListener('keydown', (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
            analyzeResume();
        }
    });

    // ========================================
    // Functions
    // ========================================

    /**
     * Handle text input - update character and word count
     */
    function handleTextInput() {
        const text = resumeInput.value;
        const chars = text.length;
        const words = text.trim() ? text.trim().split(/\s+/).length : 0;

        charCount.textContent = `${chars} characters`;
        wordCountEl2.textContent = `${words} words`;

        // Reset file name when typing
        if (text.length > 0) {
            fileName.textContent = '';
        }
    }

    /**
     * Handle file upload
     */
    function handleFileUpload(e) {
        const file = e.target.files[0];
        
        if (!file) return;

        // Check file type
        const allowedTypes = ['.txt', '.md'];
        const fileName_str = file.name.toLowerCase();
        const isAllowed = allowedTypes.some(type => fileName_str.endsWith(type));

        if (!isAllowed) {
            showError('Please upload a .txt or .md file');
            fileInput.value = '';
            return;
        }

        // Read file content
        const reader = new FileReader();
        reader.onload = (event) => {
            resumeInput.value = event.target.result;
            fileName.textContent = `✓ ${file.name}`;
            handleTextInput();
        };

        reader.onerror = () => {
            showError('Error reading file');
        };

        reader.readAsText(file);
    }

    /**
     * Analyze resume - main function
     */
    async function analyzeResume() {
        const resumeText = resumeInput.value.trim();

        // Validation
        if (!resumeText) {
            showError('Please enter or upload your resume text');
            return;
        }

        if (resumeText.length < 50) {
            showError('Resume text is too short (minimum 50 characters)');
            return;
        }

        // Show loading state
        setLoadingState(true);

        try {
            const response = await fetch(API_URL, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ resume_text: resumeText })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Analysis failed');
            }

            // Display results
            displayResults(data);

        } catch (error) {
            console.error('Analysis error:', error);
            
            // If it's a network error, show a more helpful message
            if (error.name === 'TypeError' && error.message === 'Failed to fetch') {
                showError('Cannot connect to server. Make sure Flask is running on port 5000');
            } else {
                showError(error.message);
            }
        } finally {
            setLoadingState(false);
        }
    }

    /**
     * Display analysis results with animations
     */
    function displayResults(data) {
        // Show results section
        resultsSection.classList.add('show');

        // Update score with animation
        animateScore(data.score);

        // Update category
        updateCategory(data.category, data.score);

        // Update stats
        matchedKeywordsEl.textContent = data.matched_keywords;
        wordCountEl.textContent = data.word_count;
        
        // Calculate keyword density
        const density = data.word_count > 0 
            ? ((data.matched_keywords / data.word_count) * 100).toFixed(1)
            : 0;
        keywordDensityEl.textContent = `${density}%`;

        // Update keywords found
        updateKeywordsList(data.keywords_found, keywordsFoundEl);

        // Update missing keywords
        updateMissingKeywords(data.missing_important);

        // Update tips based on score
        updateTips(data.score, data.matched_keywords, data.word_count);

        // Animate progress ring
        animateProgressRing(data.score);

        // Scroll to results
        setTimeout(() => {
            resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 100);
    }

    /**
     * Animate score number counting up
     */
    function animateScore(targetScore) {
        const duration = 1500;
        const startTime = performance.now();
        const startScore = 0;

        function updateScore(currentTime) {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            // Easing function (ease-out)
            const easeOut = 1 - Math.pow(1 - progress, 3);
            const currentScore = Math.round(startScore + (targetScore - startScore) * easeOut);
            
            scoreNumber.textContent = currentScore;

            if (progress < 1) {
                requestAnimationFrame(updateScore);
            }
        }

        requestAnimationFrame(updateScore);
    }

    /**
     * Update score category badge
     */
    function updateCategory(category, score) {
        scoreCategory.textContent = category;
        scoreCategory.className = 'score-category';

        if (score >= 80) {
            scoreCategory.classList.add('excellent');
        } else if (score >= 60) {
            scoreCategory.classList.add('good');
        } else if (score >= 40) {
            scoreCategory.classList.add('fair');
        } else {
            scoreCategory.classList.add('needs-improvement');
        }
    }

    /**
     * Update keywords list with animation
     */
    function updateKeywordsList(keywords, container) {
        container.innerHTML = '';

        if (!keywords || keywords.length === 0) {
            container.innerHTML = '<span class="keyword-tag">No keywords found</span>';
            return;
        }

        keywords.forEach((keyword, index) => {
            const tag = document.createElement('span');
            tag.className = 'keyword-tag';
            tag.textContent = keyword;
            tag.style.animationDelay = `${index * 0.05}s`;
            container.appendChild(tag);
        });
    }

    /**
     * Update missing keywords section
     */
    function updateMissingKeywords(missing) {
        missingKeywordsEl.innerHTML = '';

        if (!missing || missing.length === 0) {
            missingKeywordsEl.innerHTML = '<span class="keyword-tag">Great job! All important keywords found</span>';
            return;
        }

        missing.forEach((keyword, index) => {
            const tag = document.createElement('span');
            tag.className = 'keyword-tag missing';
            tag.textContent = keyword;
            tag.style.animationDelay = `${index * 0.05}s`;
            missingKeywordsEl.appendChild(tag);
        });
    }

    /**
     * Update tips based on analysis
     */
    function updateTips(score, matchedKeywords, wordCount) {
        const tips = [];

        if (score < 40) {
            tips.push('Your resume needs significant improvement. Focus on adding more relevant technical skills.');
        }

        if (matchedKeywords < 10) {
            tips.push('Add more technical keywords related to software development (Python, JavaScript, React, AWS, etc.)');
        }

        if (wordCount < 300) {
            tips.push('Your resume seems too short. Consider adding more detail about your projects and experience.');
        }

        if (wordCount > 1000) {
            tips.push('Your resume is quite long. Consider condensing it to highlight the most relevant information.');
        }

        if (score >= 40 && score < 60) {
            tips.push('Good start! Add more specific technical skills and quantify your achievements.');
        }

        if (score >= 60 && score < 80) {
            tips.push('Almost there! Add a few more keywords and ensure your experience descriptions are detailed.');
        }

        if (score >= 80) {
            tips.push('Excellent! Your resume is well-optimized. Keep it updated with new skills.');
        }

        // Always add these tips
        tips.push('Use action verbs (Built, Developed, Implemented, Led) in your experience descriptions');
        tips.push('Quantify achievements with numbers (e.g., "Improved performance by 40%")');

        // Update tips list
        tipsList.innerHTML = tips.map(tip => `<li>${tip}</li>`).join('');
    }

    /**
     * Animate progress ring
     */
    function animateProgressRing(score) {
        const circle = document.querySelector('.progress-ring-fill');
        const radius = circle.r.baseVal.value;
        const circumference = radius * 2 * Math.PI;
        
        // Set stroke dasharray and offset
        circle.style.strokeDasharray = `${circumference} ${circumference}`;
        
        const offset = circumference - (score / 100) * circumference;
        
        // Animate after a small delay
        setTimeout(() => {
            circle.style.strokeDashoffset = offset;
        }, 100);
    }

    /**
     * Set loading state
     */
    function setLoadingState(isLoading) {
        if (isLoading) {
            analyzeBtn.classList.add('loading');
            analyzeBtn.disabled = true;
            loadingOverlay.classList.add('show');
        } else {
            analyzeBtn.classList.remove('loading');
            analyzeBtn.disabled = false;
            loadingOverlay.classList.remove('show');
        }
    }

    /**
     * Show error toast
     */
    function showError(message) {
        errorMessage.textContent = message;
        errorToast.classList.add('show', 'error');
        
        // Auto-hide after 5 seconds
        setTimeout(() => {
            errorToast.classList.remove('show', 'error');
        }, 5000);
    }

    // ========================================
    // Initialize SVG gradient for progress ring
    // ========================================

    function initProgressRingGradient() {
        const svg = document.querySelector('.progress-ring');
        
        // Create gradient element
        const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
        const gradient = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
        gradient.setAttribute('id', 'progressGradient');
        gradient.setAttribute('x1', '0%');
        gradient.setAttribute('y1', '0%');
        gradient.setAttribute('x2', '100%');
        gradient.setAttribute('y2', '100%');

        // Create gradient stops
        const stop1 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop1.setAttribute('offset', '0%');
        stop1.setAttribute('stop-color', '#6366f1');

        const stop2 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop2.setAttribute('offset', '100%');
        stop2.setAttribute('stop-color', '#8b5cf6');

        gradient.appendChild(stop1);
        gradient.appendChild(stop2);
        defs.appendChild(gradient);
        svg.insertBefore(defs, svg.firstChild);

        // Update progress ring to use gradient
        const progressRing = document.querySelector('.progress-ring-fill');
        progressRing.style.stroke = 'url(#progressGradient)';
    }

    // Initialize on load
    initProgressRingGradient();
});
